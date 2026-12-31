# 第 10 周：可靠性与可观测性

参考：配套代码 `agent-lab/07-reliability-eval/main.py`；项目代码在 `app/agent/`（循环、运行时、执行与服务层）与 `app/observability/`（日志、指标、追踪），固定评测对比报告在 `docs/reports/week10-evaluation.md`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：已完成。** 2026-12-19 五项任务与六项验收全部通过，离线测试 **226 个**。

## 本节目标

- 让重试、工具超时、重复副作用、取消与任务追踪在两种编排方式下行为可预测；
- 分清哪些失败可以重试、哪些必须立刻失败，重试有上限、有退避、有日志；
- 副作用操作至多执行一次，重复请求与重复审批都不能让它再跑一遍；
- 任务出了问题能事后查：追踪记录重启后还在，失败有稳定分类，成本有估算。

## 这周学什么

第 10 周是阶段 2 里从「功能齐全」转向「行为可预测」的一周。路线图列了九个学习点，每一个都要落到可配置、可测试、可观察的实现上：

| 知识点 | 核心问题 | 项目落点 |
| --- | --- | --- |
| 超时控制 | 模型与工具各等多久？超时后对外是什么错误？ | `AGENT_MODEL_TIMEOUT_SECONDS`、`AGENT_TOOL_TIMEOUT_SECONDS`，`app/tools/registry.py` 的 `ToolSpec.execute_async` |
| 有限次数重试 | 哪些错误值得再试？最多试几次？ | `app/models/openai_compat.py` 的 `OpenAICompatibleClient.generate`，`retryable` 标记在 `app/models/base.py` |
| 指数退避 | 重试间隔怎么涨？服务商说了 `Retry-After` 怎么办？ | 同上，`parse_retry_after` 与退避计算 |
| 幂等性 | 重复请求、重复审批会不会让副作用跑两遍？ | `app/approvals/service.py` 的 `_operation_key`、`_execute_once`，`app/persistence/repository.py` 的 `claim_tool_operation` |
| 请求取消 | 客户端断开后，后台还在跑什么？终态记什么？ | `app/api/streaming.py` 的 `stream_with_disconnect`，`app/agent/execution.py` 的 `AgentExecutionStore` |
| 工具调用追踪 | 一次任务事后能查到什么？重启后还在吗？ | `app/observability/tracing.py` 的 `build_task_trace`，`GET /tasks/{id}/trace` |
| 结构化日志 | 日志能关联到请求与任务吗？敏感字段会不会漏？ | `app/observability/logging.py` 的 `log_event`，`app/observability/context.py` |
| 成本统计 | token 用量怎么换算成可读的估算？ | `calculate_estimated_cost` 与 `CostPolicy` |
| 失败分类 | 失败是模型的问题、工具的问题还是客户端的问题？ | `classify_failure` 与稳定的错误码体系 |

还要补上路线图没单列、但项目里一起做的两件：**指标**（`app/observability/metrics.py` 的 `MetricsRegistry`，让请求与运行结果可数）与**固定评测回归**（重跑第 6 周评测集，证明加固没有改坏行为）。学习顺序建议：先跑配套示例建立骨架感，再按「重试 → 超时 → 幂等 → 取消 → 追踪」的顺序读代码，最后用评测报告确认没有回归。贯穿全周的一条主线是：**每种失败都要有明确的分类、有限的处置和可查的记录**。

## 概念讲解

### 重试与超时：先分清「暂时」和「必然」

`AGENT_MODEL_MAX_ATTEMPTS` 把模型调用的尝试次数限制在 1–5 次，`AGENT_MODEL_RETRY_BACKOFF_SECONDS` 控制指数退避。只有超时和服务商的暂时性响应可以重试；鉴权失败、模型输出不合法这类「再试多少次都一样」的错误立刻失败。配套代码 `agent-lab/07-reliability-eval/main.py` 里的 `call_with_retry` 是最小版：失败先记下、继续试，全部失败才抛最后一次的异常——注意它演示的是骨架，项目里还多了「哪些异常值得重试」的分类判断。

每次工具执行都受 `AGENT_TOOL_TIMEOUT_SECONDS` 约束，默认 10 秒，人工审批后恢复执行的那次也不例外。手动与 LangGraph 两种运行共用同一执行原语，所以超时统一变成失败的 `TOOL_TIMEOUT` 步骤与 HTTP 504，且不把原始异常文本暴露出去。计划外的加固把审批执行也挪到了同一条异步注册表路径上：审批通过的同步与异步处理函数都遵守配置的超时，超时失败会把审批与任务都持久化为失败、错误码 `TOOL_TIMEOUT`；对已超时副作用的重复请求复用失败的幂等记录，不再调用处理函数。

### 超时不等于「没发生」：未知结果

这是本周最容易想错的一点。超时限制的是调用方等多久，不必然限制工作本身：同步处理函数跑在工作线程里，超时和取消都终止不了它，所以它可能在超时报告之后才把副作用落下去；异步处理函数也可能在超时前已经动过手。因此已超时的副作用记为**未知结果**，而不是已知失败：审批、任务与幂等声明都以 `TOOL_OPERATION_OUTCOME_UNKNOWN` 失败，并给出「重试前先核实」的提示；声明保持终态，副作用永不重新执行；完全相同的重试会回放这个未知结果。取消一个已审批的副作用执行时，操作声明上记同样的未知结果，而审批与任务保持 `CLIENT_DISCONNECTED`。被放弃的同步处理函数迟到的完成或失败会被记录日志，只记工具名与结果。还有一条快速失败规则：注册 `side_effect` 工具却不带 `requires_approval` 直接报错，因为只有审批路径会声明幂等记录。

### 副作用幂等：先声明，再执行

副作用工具的操作键由工具名与规范化参数推导。SQLite 原子地插入第一条 `in_progress` 声明——「原子」的意思是并发下只有一个能抢到。完成的结果会被存下来，后续审批或重复请求直接复用；失败的副作用绝不悄悄再执行一次。审批声明与副作用声明是两个独立的持久化边界，但都原子、都能熬过进程重启。

### 取消：断开要一路传到底

`stream_with_disconnect` 在 SSE 客户端离开时取消它的生产者。取消要穿过服务层、手动循环或 LangGraph 流、模型调用、工具调用，一直到持久化清理；`AgentExecutionStore` 记录 `CLIENT_DISCONNECTED`，LangGraph 在 `finally` 里关闭自己的异步流。计划外的加固还处理了「请求被取消时正好有已审批工具在飞」的情况：审批、父任务与副作用幂等声明在一个事务里一起进入终态失败、错误码 `CLIENT_DISCONNECTED`，重试不会卡在 `executing`，也不会把同一副作用再做一遍。

### 追踪与失败分类：事后能查

追踪记录从持久化的任务行推导，而不是只存在内存里，所以已完成、已失败、等待审批的任务在重启后仍可查。稳定的失败分类区分：模型超时、服务商失败、模型输出不合法、工具超时、工具失败、审批被拒、客户端断开、持久化问题、步数上限、内部错误。

流式执行中的领域失败到达执行存储时保留其经校验的运行结果，失败任务因此留得住模型调用次数、token 用量与产生错误的那几步，不会塌缩成空指标。后续模型调用失败时同样如此：流式结果保留此前成功的调用、累计用量与已完成的工具步骤，两种编排的持久化追踪都成立。

成本按累计的提示与补全 token 计算：

- `AGENT_PROMPT_COST_PER_MILLION`（默认 `0.50`）；
- `AGENT_COMPLETION_COST_PER_MILLION`（默认 `1.50`）。

这是可配置的估算，不是服务商账单。追踪里永远不包含 API 密钥、原始上游响应体或完整的工具参数。配套示例里的 `Metrics` 计数器与 `readiness` 就绪检查演示的是可观测性的另一面：指标让问题可数，就绪检查要求依赖全好才算就绪——任一依赖坏掉就返回 `False`，别把流量放进来。

### 重试的判定：`retryable` 标记与 `Retry-After`

项目里「哪些错误可重试」不是靠字符串匹配，而是靠异常类型上的标记。`app/models/base.py` 的 `ModelClientError` 默认 `retryable = False`，只有 `ModelTimeoutError` 与 `ModelTransientError` 把它置为 `True`；鉴权、配置、响应不合法等错误从类型上就不可重试。`OpenAICompatibleClient.generate` 的重试循环读这个标记：不可重试或已达 `max_attempts` 就立刻抛；可重试则算等待时间——配置的指数退避 `retry_backoff_seconds * 2 ** (attempt - 1)` 与服务商 `Retry-After` 给出的下限取较大者，**永远不比服务商要求的时间更早重试**。还有一个细节值得学：`parse_retry_after` 解析出过长的等待（超过上限）时，不硬睡也不违令重试，而是把错误连同等待要求一起抛给调用方。重试不是「失败了就再来」，而是「在对方允许的节奏内有限再来」。

配置侧同样有界：`app/core/config.py` 的 `validate_model_max_attempts` 把尝试次数限制在 1–5，`validate_model_retry_backoff_seconds` 校验退避为有限数，`Settings` 默认 3 次尝试、0.25 秒起步退避。配置写错在启动时就报错，而不是运行时才发现重试了无限次。每次重试都记结构化日志事件 `model.request.retrying`，带尝试序号与上限——验收里「重试有日志」指的就是这个。

### 工具超时的实现：等多久与做多久是两回事

`app/tools/registry.py` 的 `ToolSpec.execute_async` 是超时的落点，两种处理函数走两条路：异步处理函数用带超时的 await 等待，超时后协程被协作式取消；同步处理函数跑在工作线程里，超时只能让调用方停止等待，**线程本身停不下来**。这正是「未知结果」的根源：同步副作用可能在超时报告之后才落地。被放弃的线程迟到完成或失败时会被记录日志（只记工具名与结果），方便事后对账。超时统一抛 `ToolTimeoutError`（错误码 `TOOL_TIMEOUT`），上层 `app/agent/runtime.py` 的 `execute_tool_call` 把它记成失败步骤并喂回模型；审批路径里则进一步升级为 `TOOL_OPERATION_OUTCOME_UNKNOWN`，因为那里涉及副作用。

注册期还有一条快速失败规则：`ToolSpec.__post_init__` 规定 `side_effect=True` 必须同时 `requires_approval=True`，否则构造即报错。原因写在类注释里：只有审批路径会声明持久化幂等记录，副作用若能在循环里直接执行，重复步骤或重试就能把它再跑一遍且无人察觉。把不变量放在构造期，比在每个调用点检查可靠得多。

### 幂等键怎么算：规范化参数的哈希

`app/approvals/service.py` 里，副作用的操作键由 `_operation_key` 生成：工具名加规范化参数 JSON 的 SHA-256。规范化（`_canonical_arguments`）做了三件事：先用工具的参数模型校验并填充默认值（`spec.validated_values`），让「写法不同但执行相同」的参数得到同一个键；再递归规范化数值、Unicode 等表示形式；最后用排序键、无多余空格的 JSON 序列化。键算好后，`_execute_once` 先调 `SQLiteRepository.claim_tool_operation` 原子抢占声明：抢到才执行；没抢到则看已有记录——已完成就回放结果，已失败就回放失败，还在 `in_progress` 就明确报 `TOOL_OPERATION_IN_PROGRESS`，而不是傻等或重复执行。执行结束用 `finish_tool_operation` 把结果或失败写回声明。审批本身也有独立的原子声明（`claim_approval`），重复审批走「未抢到」分支，从已记录的结果对账修复，绝不重新执行工具。两个声明、两个边界，但都落库、都熬得过重启。

### 取消的传播链

取消不是一个点，而是一条链。`app/api/streaming.py` 的 `stream_with_disconnect` 用一个生产者任务加队列把事件流与 HTTP 响应解耦，消费者轮询 `request.is_disconnected()`，发现断开就 `producer.cancel()` 并等它真正结束。取消信号随后穿过 `AgentExecutionStore`（`app/agent/execution.py`）、服务层、手动循环或 LangGraph 流、模型与工具调用；执行存储在 `CancelledError` 分支里把任务持久化为 `CLIENT_DISCONNECTED`，并保留已完成的步骤与用量。审批执行被取消时，`ApprovalService._cancel_quietly` 把审批、父任务与副作用声明在一个事务里一起终态化：副作用声明记未知结果（它可能已落地），审批与任务记 `CLIENT_DISCONNECTED`。这样重试不会卡在 `executing`，也不会把同一副作用再做一遍。注意区分两种取消：客户端断开与服务关停（`SERVICE_SHUTTING_DOWN`）是不同的终态，日志与追踪里分得清。

### 可观测性的三件套：日志、指标、追踪

三者回答不同的问题，不要混用：

- **结构化日志**（`app/observability/logging.py` 的 `log_event`）回答「发生了什么事件」：JSON 一行一条，自动带上上下文绑定的 `request_id` 与 `task_id`（`app/observability/context.py` 的 `bind_request_id`/`bind_task_id`），所以一次任务的模型、工具、审批日志能串起来。字段名命中敏感清单（`arguments`、`api_key`、`authorization`、`prompt`、`result` 等）时值被替换为 `[redacted]`，嵌套结构里也一样；但这只是纵深防御，调用方仍应只传计数、错误码与 id，不传内容。
- **指标**（`app/observability/metrics.py` 的 `MetricsRegistry`）回答「发生了多少次」：请求总数、按状态码分布、平均延迟、Agent 运行成败、模型与工具调用总数、审批决策计数。刻意不做按路径、按工具、按客户端的标签——标签来自调用方输入会无界增长，还可能把参数与地址漏进快照。它是进程内计数，重启归零、多进程不共享，这个边界在模块注释里写明了。
- **任务追踪**（`app/observability/tracing.py` 的 `build_task_trace`）回答「这一次任务经历了什么」：从持久化的任务行推导生命周期、模型调用与工具步骤事件，附耗时、用量、失败分类与成本估算。`classify_failure` 把错误码映射成稳定分类（`model_timeout`、`tool_timeout`、`client_disconnected`、`step_limit` 等），`calculate_estimated_cost` 按 `CostPolicy` 的每百万 token 价格估算，并对溢出与非有限值做防护，宁可报错也不输出非法 JSON 数字。追踪里工具步骤只记参数的键名与「结果是否存在」，不记参数值与结果内容。

配套示例里的 `Metrics` 与 `readiness` 是这套东西的极简版：计数器让问题可数，就绪检查要求依赖全好。项目里对应的真实探针是 `/health`（存活）与 `/ready`（就绪，查数据库可写、模型配置与知识库状态）——两者分工不同，混为一谈会导致依赖坏掉时容器被反复重启。

### 当前限制

- 幂等覆盖已注册的副作用工具及其人工审批路径，不是通用的 HTTP 请求回放缓存；
- 同步处理函数无法被超时或取消强制终止；副作用超时后效果仍可能落地，所以记录为未知结果，用不同参数重试前必须人工核实；
- 第一条声明还在 `in_progress` 时，并发的相同副作用会明确失败，而不是等它完成；
- 成本用配置的 token 价格，不含服务商折扣、缓存 token、推理 token 或传输费用；
- 追踪里的模型调用条目由持久化的调用次数重建；单次重试尝试的载荷留在结构化日志里，不进任务行。

## 动手练习

1. 跑配套示例，观察重试次数、指标计数与就绪判断：

   ```bash
   python agent-lab/07-reliability-eval/main.py
   ```

   预期输出断言通过一行。把示例里「第 3 次才成功」改成「永远失败」，确认抛的是最后一次异常；再想一想：哪些异常根本不该进重试。

2. 项目任务要点（对应下方本周任务）：给模型重试加上限与指数退避并做成可配置；强制工具超时，为副作用工具持久化原子幂等声明；做重启后仍可查的任务追踪、失败分类与可配置成本估算；加固两种编排的取消；最后重跑固定评测，记录本周基线。

3. 读重试判定（约 20 分钟）：打开 `app/models/base.py`，找出哪些异常 `retryable = True`、哪些不是；再读 `app/models/openai_compat.py` 的 `generate` 重试循环，回答三个问题——退避公式是什么、`Retry-After` 如何参与、等待过长时为什么抛错而不是硬睡。把答案和配套示例 `call_with_retry` 对照：示例缺了哪三样（分类、退避、日志）？

4. 制造一次可观察的失败：启动服务后跑一个正常任务，记下 `task_id`，再查 `GET /tasks/{id}/trace`，对照 `build_task_trace` 的代码指出每个字段的来源；然后中途断开一次流式请求（`curl -N` 后 Ctrl-C），查该任务的追踪，确认失败分类是 `client_disconnected` 且已完成步骤还在。

5. 验证幂等：按演示流程触发一个需审批的副作用（如 `delete record-demo`），审批一次，再用同一 `approval_id` 审批第二次。预期：第二次返回同一结果，工具没有再执行。再想一想：如果两次审批并发到达，靠的是哪一层保证（提示：`claim_approval` 与 `claim_tool_operation` 两个原子声明）？

6. 指标与日志对账：请求几个接口后看 `GET /metrics` 的计数变化，再翻服务日志，用同一个 `request_id` 把一次任务的事件串起来，并确认日志里没有参数值与密钥。这一步练的是「查问题时先看哪一层」：先指标看量级，再日志看事件，最后追踪看单次任务。

## 常见坑

- **什么都重试**：鉴权失败、输出不合法重试多少次都一样，只会放大延迟与账单。先分类，再重试。
- **重试无上限、无退避**：故障时所有请求一起猛敲服务商，把暂时故障打成雪崩。
- **把超时当失败**：超时只说明没等到结果，副作用可能已经落地。记未知结果、禁止自动重跑、要求人工核实。
- **幂等靠内存集合**：进程一重启就忘光，重复请求照样重复执行。声明必须落库且原子抢占。
- **取消只停表面**：客户端断开了，后台还在跑模型和工具，既费钱又可能落副作用。取消要一路传到最底层并落终态。
- **追踪里塞敏感信息**：密钥、原始响应体、完整工具参数都不该进追踪与日志，查问题不需要它们。

- **重试没有抖动与总时限意识**：本项目的退避是确定性的指数增长，规模小没问题；请求量大时所有客户端同节奏重试会形成尖峰，生产系统通常还要加随机抖动并给整轮调用设总时限。
- **幂等键算错口径**：用原始参数字符串做键，键序不同、默认值缺省、数值表示不同都会算成不同操作，重复执行就漏过去了。先校验填充、再规范化、最后哈希。
- **把 `in_progress` 当失败重试**：声明还在进行中说明另一个执行者正在做同一件事，此时再执行就是重复副作用。明确失败并提示稍后核对，而不是排队等或直接重跑。
- **取消后不落终态**：只停掉协程不写库，任务永远停在 `running`，重启后也没人知道它死在哪。取消路径和正常路径一样要持久化终态与已完成步骤。
- **指标标签无界**：把路径、工具名、用户 id 做成指标标签，内存随输入增长还泄漏信息。聚合计数只留有界维度，细节去日志与追踪里查。
- **成本当账单**：估算是配置价格乘 token 数，不含折扣、缓存与推理 token。拿它做相对比较可以，拿它对账不行，文档与字段命名都要写明是估算。

## 验收标准

路线图对第 10 周的验收是六条，落到本项目即下方验收清单的六项。逐条判断口径如下：

- **超时齐全**：模型调用与工具调用都有显式超时且可配置、经校验；审批后恢复执行的那次工具调用同样受超时约束，没有「后门路径」。
- **重试有限且有据**：只有 `retryable` 的暂时错误重试，次数有上限（1–5）、间隔指数退避并尊重 `Retry-After`，每次重试有结构化日志，最终映射为稳定对外错误码。
- **副作用至多一次**：重复请求与重复审批都复用持久化声明的结果；并发相同副作用明确失败；超时或取消的副作用记未知结果且永不自动重跑。
- **取消干净**：客户端断开后两种编排都取消到底，任务持久化为 `CLIENT_DISCONNECTED`，不留残余任务、不卡在中间状态。
- **追踪可查**：重启后 `GET /tasks/{id}/trace` 仍能给出生命周期、模型与工具事件、耗时、用量、调用次数、失败分类与估算成本，且不含密钥与完整参数。
- **无行为回归**：固定评测相对第 6 周基线无无法解释的退步——可靠性加固不应该改变正常路径的行为，评测报告就是证据。

## 本周任务

- [x] W10-T01（[Issue #147](https://github.com/code-chenxi/agent-starter/issues/147) /
  [PR #152](https://github.com/code-chenxi/agent-starter/pull/152)）加入有上限、
  可配置、带指数退避的模型重试。
- [x] W10-T02（[Issue #148](https://github.com/code-chenxi/agent-starter/issues/148) /
  [PR #153](https://github.com/code-chenxi/agent-starter/pull/153)）强制工具超时，
  并为副作用工具持久化原子幂等声明。
- [x] W10-T03（[Issue #149](https://github.com/code-chenxi/agent-starter/issues/149) /
  [PR #154](https://github.com/code-chenxi/agent-starter/pull/154)）加入重启后仍可查的
  任务追踪、失败分类与可配置成本估算。
- [x] W10-T04（[Issue #150](https://github.com/code-chenxi/agent-starter/issues/150) /
  [PR #155](https://github.com/code-chenxi/agent-starter/pull/155)）加固手动与
  LangGraph 两种执行的取消。
- [x] W10-T05（[Issue #151](https://github.com/code-chenxi/agent-starter/issues/151) /
  [PR #156](https://github.com/code-chenxi/agent-starter/pull/156)）
  重跑固定评测，记录第 10 周基线。

## 验收清单

- [x] 模型与工具调用都有显式超时；只有暂时性的模型错误在经校验的上限内重试。
- [x] 重试次数有上限、有日志，并映射为稳定的对外错误。
- [x] 重复请求与重复审批调用让已持久化的副作用操作至多执行一次。
- [x] 客户端断开会取消两种编排、持久化 `CLIENT_DISCONNECTED`，且不留残余任务。
- [x] `GET /tasks/{id}/trace` 在重启后仍能给出生命周期、模型与工具事件、耗时、用量、模型调用次数、失败分类与估算成本。
- [x] 固定评测相对第 6 周无行为回归。

## 运行与验证

```bash
.venv/bin/python -m pytest -q
```

跑一个任务并查看它的追踪：

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'

curl -s http://127.0.0.1:8000/tasks/<task_id>/trace
```

重新生成固定评测：

```bash
.venv/bin/python -m app.evaluation \
  --json-output /tmp/week10-evaluation.json \
  --markdown-output /tmp/week10-evaluation.md
```

2026-12-19 的验证结果：

- `226 passed`，完全离线；
- 固定评测 `25/25`，相对第 6 周，工具、参数、异常、token 与成本指标均无变化；
- 保存的对比报告：`docs/reports/week10-evaluation.md` 与 `docs/reports/week10-evaluation.json`。

## 小结

可靠性不是「不出错」，而是出错时行为可预测：暂时错误有限重试、必然错误立刻失败、超时记未知结果而不是假装失败、副作用先原子声明再执行且至多一次、断开取消一路传到底并落终态。可观测性则保证事后查得清：追踪落库、失败有分类、成本有估算、敏感信息不进记录。两种编排共用同一套原语，这些保证才不会因切换编排而失效。
