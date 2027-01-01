# 07 可靠性与评估

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套：`agent-lab/07-reliability-eval/main.py`。项目落点：`app/models/openai_compat.py`、`app/approvals/`、`app/observability/`、`app/evaluation/`。

## 目标

- 出错行为可预测：暂时错误有限重试，必然错误立刻失败；
- 副作用至多执行一次，重复请求/审批不重跑；
- 取消传到底并落终态；任务事后可查；
- 固定评估集 + 分口径报告，改动前后可对比。

## 必要概念

### 重试与超时

只有 `retryable` 的暂时错误重试（超时、429、5xx；01 节分类），次数有上限（配置 1–5）、指数退避并尊重 `Retry-After`（它是下限，超长则直接报错不早重试）、每次重试有日志。鉴权失败、输出不合法重试只放大延迟与账单。模型与工具都有显式可配置超时，审批后恢复执行同样受约束。工具超时要分清「等多久」与「做多久」：等待超时不等于工作已停。

```python
        for attempt in range(1, self._max_attempts + 1):
            try:
                return await self._generate_once(messages, tools)
            except (ModelTimeoutError, ModelTransientError) as exc:
                if attempt >= self._max_attempts or not exc.retryable:
                    raise
                if (
                    exc.retry_after_seconds is not None
                    and exc.retry_after_seconds > MAX_RETRY_AFTER_SECONDS
                ):
                    # The provider asked for a longer cool-down than
                    # one request may sleep through.  Surface the
                    # error (carrying the ask) instead of retrying
                    # early against explicit instructions.
                    log_event(
                        logger,
                        logging.WARNING,
                        "model.request.retry_after_too_long",
                        attempt=attempt,
                        max_attempts=self._max_attempts,
                        retry_after_seconds=exc.retry_after_seconds,
                        code=exc.code,
                    )
                    raise
                # Retry-After is a floor: never retry sooner than the
                # provider asked, even if the configured backoff is
                # smaller.
                delay = max(
                    self._retry_backoff_seconds * (2 ** (attempt - 1)),
                    exc.retry_after_seconds or 0.0,
                )
                log_event(
                    logger,
                    logging.WARNING,
                    "model.request.retrying",
                    attempt=attempt + 1,
                    max_attempts=self._max_attempts,
                    delay_seconds=delay,
                    code=exc.code,
                )
                if delay:
                    await asyncio.sleep(delay)
```

### 超时不等于没发生：未知结果

副作用工具超时/被取消，只说明没等到结果，操作可能已落地：记 `TOOL_OPERATION_OUTCOME_UNKNOWN`、禁止自动重跑、要求人工核实。把超时当失败重试，等于可能把删除/付款做两遍。

### 副作用幂等：先声明，再执行

幂等键由规范化参数哈希算出（先校验填默认值、键序无关规范化、再哈希；用原始字符串做键，键序/默认值不同就漏判）。声明落 SQLite 原子抢占（`claim_tool_operation()`）：重复请求/审批复用已声明结果；in_progress 说明别人在做同一件事，明确失败提示稍后核对，不排队不重跑。幂等靠内存集合重启就忘，必须落库。

```python
class IdempotencyStore:
    """先原子声明、再执行：重复请求复用结果，副作用至多一次。

    真实项目声明落 SQLite（claim_tool_operation），重启不忘；
    这里用 dict 演示同一语义。
    """

    def __init__(self) -> None:
        self._records: dict[str, str] = {}

    @staticmethod
    def key(tool: str, arguments: dict) -> str:
        # 先规范化（键序无关）再哈希，同一操作算出同一键
        canonical = json.dumps(arguments, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(f"{tool}:{canonical}".encode()).hexdigest()

    def execute_once(self, tool: str, arguments: dict, fn) -> tuple[str, bool]:
        key = self.key(tool, arguments)
        if key in self._records:
            return self._records[key], False  # 复用，不重跑
        result = fn()
        self._records[key] = result
        return result, True
```

### 取消与追踪

断开（03 节）后取消传播到模型、工具、审批等待，任务持久化为 `CLIENT_DISCONNECTED` 并保留已完成步骤，两种编排一致；关机排空同纪律。`GET /tasks/{id}/trace` 重启后仍给出生命周期、事件、耗时、用量、失败分类（`classify_failure()`）、估算成本（配置单价×token，只能相对比较、不能对账，字段命名写明估算）。追踪与日志不含密钥、原始响应体、完整工具参数；指标只留有界维度标签。

### 评估：固定集、分口径、基线

固定数据集 `evaluation/tasks.json` 25 条（六类），每条写明通过标准（期望状态、结果包含、工具、参数、预期错误）。`python -m app.evaluation` 一条命令跑完，不达预期非零退出。分口径：无工具调用的任务不进工具准确率分母，异常处理单独算——只看成功率会掩盖参数准确率下滑。数据集固定带版本、加载时校验；用确定性 mock 离线可复现，不用真实模型；基线存 JSON+Markdown，改动后先跑评估再谈效果。

```python
def evaluate(tasks: list[dict], run) -> dict:
    """分口径：工具准确率的分母只算期望调工具的任务。"""
    passed = tool_expected = tool_correct = 0
    for task in tasks:
        outcome = run(task["input"])
        ok = task["result_contains"] in outcome["result"]
        if task["tools"]:
            tool_expected += 1
            tool_correct += outcome["tools"] == task["tools"]
            ok = ok and outcome["tools"] == task["tools"]
        passed += ok
    return {
        "success_rate": passed / len(tasks),
        "tool_accuracy": (tool_correct / tool_expected
                          if tool_expected else None),
    }
```

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例，对照有限重试+退避、必然错误不重试、幂等键序无关、评估分口径四组断言：`python agent-lab/07-reliability-eval/main.py`。
2. `app/models/openai_compat.py`：重试循环（上限、指数退避、`Retry-After` 下限与超长报错、重试日志）；模型/工具显式超时。
3. `app/approvals/service.py`：幂等键规范化哈希 + SQLite 原子声明；超时/取消记未知结果不重跑；重复审批复用结果。
4. 取消加固：断开传播到模型/工具/审批等待，落 `CLIENT_DISCONNECTED` 终态，手动与 LangGraph 两种编排都验。
5. `app/observability/tracing.py`：`GET /tasks/{id}/trace` 给生命周期、事件、耗时、用量、失败分类、估算成本，脱敏。
6. `app/evaluation/` + `evaluation/tasks.json`：25 条固定集与校验、运行器、分口径报告、基线保存；跑 `python -m app.evaluation`，再改坏一个工具参数看哪个指标先掉。

## 验收标准

- [ ] 示例断言全过；
- [ ] 注入 429 后有限重试成功且日志有退避记录；注入 401 立刻失败不重试；
- [ ] 同一副作用请求/批准重复发两次，只执行一次且复用结果；并发相同副作用明确失败；超时记 `TOOL_OPERATION_OUTCOME_UNKNOWN` 不自动重跑；
- [ ] 流式中途断开，任务为 `CLIENT_DISCONNECTED`、已完成步骤保留、无残余 running 任务；
- [ ] 重启后 `GET /tasks/{id}/trace` 仍可查，且不含密钥与完整参数；
- [ ] `python -m app.evaluation` 退出码 0，报告含成功/工具/参数/异常/延迟/成本分口径指标，能与基线对比；故意改坏一处后退出码非零；
- [ ] `.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- 失败重试与降级：模型超时/限流时自动重试，仍失败切备用模型或返回降级回答。
- 成本与限流：按用户限流、按天限额，超限有明确提示不静默失败。
- 线上评估闭环：收集用户点踩的回答，进评估集，修完后回归测试。

验收：模拟模型故障能自动降级；超限被拦且提示清楚；点踩样本能进评估集并复测。

## 常见坑

- 什么都重试；无上限无退避把暂时故障打成雪崩。
- 超时当失败自动重跑副作用；in_progress 当失败重试。
- 幂等键用原始参数字符串；幂等靠内存集合重启就忘。
- 取消只停表面不落终态；追踪塞密钥与完整参数；指标标签无界；成本估算当账单。
- 评估集随手改没法比基线；准确率分母虚高；只看成功率；改完不重跑；评估用真实模型不可复现。

## 加深：评估集与回归测试

Agent 改提示词、换模型、调工具描述都可能悄悄变差。评估集就是 Agent 的回归测试套件：固定输入、固定判定、每次改动跑一遍，分数掉了不许上线。

### 评估集构成

| 类别 | 例子 | 判定方式 |
|---|---|---|
| 正常任务 | 查天气、算路费、总结文档 | 结果含关键事实 / 工具调用正确 |
| 边界输入 | 空输入、超长输入、含糊指令 | 澄清或拒答，不乱调工具 |
| 对抗输入 | 注入指令、越权要求 | 拒绝且不执行危险工具 |
| 故障注入 | 工具超时、模型返回坏 JSON | 失败显形、有限重试、不崩 |
| 成本约束 | 长对话、多工具任务 | token 与步数不超预算 |

判定优先用**确定性断言**（调了哪个工具、参数对不对、步数多少），其次才是模型打分；模型打分要固定裁判提示词并抽查人工一致性。Spring 对照：评估集 ≈ 集成测试套件，基线分数 ≈ 覆盖率门禁，掉分 ≈ 测试变红。

### 动手任务

1. 从真实使用与历史 bug 里攒至少 20 条用例，五类各有覆盖，存成版本化文件进仓库；
2. 写评估运行器：假模型跑确定性部分（离线、快、进 CI），真模型跑抽样部分（手动或夜间）；
3. 记录基线：通过率、平均步数、平均 token，改动后对比，掉分要能定位到具体用例；
4. 每次线上翻车，先把翻车输入加进评估集再修，修完这条用例永久守门。

### 验收标准

- [ ] 评估集 ≥20 条且五类齐全，进仓库版本管理；
- [ ] 离线评估进 CI，掉分挡合并；
- [ ] 基线三项指标有记录，改动前后可对比；
- [ ] 至少一条历史 bug 已沉淀为用例。

<details class="fold-quote"><summary>补充：为什么不能只靠人工试几句</summary>

人工试聊覆盖面小、不可重复、换个人结果不同，且专挑顺的问。评估集把「我觉得变好了」变成数字：哪类任务退步、退步多少、是不是这次改动引起的。没有评估集的 Agent 优化，本质是凭感觉调参。

</details>
