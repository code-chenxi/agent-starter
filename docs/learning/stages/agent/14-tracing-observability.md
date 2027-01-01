# 14 可观测性 tracing

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套：`agent-lab/14-tracing-observability/main.py`，运行：`python agent-lab/14-tracing-observability/main.py`。项目落点：`app/observability/tracing.py`、`app/observability/context.py`、`app/observability/logging.py`。

## 目标

- 一次 Agent 运行拆成 span 树：模型调用、工具执行、审批等待各占一个 span；
- trace_id 贯穿整次运行，日志、指标、trace 靠它对齐；
- 耗时与 token 按 span 汇总，能回答「慢在哪一步、钱花在哪一步」；
- 错误 span 显形：哪一步失败、什么错误类型，一眼定位；
- 敏感属性脱敏后再进 trace，trace 系统不成为泄密通道。

贯穿原则在本篇的落点：**失败显形**的最终形态——前几篇的拒绝、熔断、跳过、过期，如果没有 trace 与日志留痕，事后全是猜测；可观测性是让所有纪律可审计、可定位的那一层。

## 必要概念

### 为什么 Agent 特别需要 tracing

普通接口慢了，看一条请求日志基本够。Agent 一次运行包含多轮模型调用、多个工具、可能并行（10 篇）、可能暂停等审批（11 篇），总耗时从几秒到几分钟。用户说「刚才那次回答又慢又错」，没有 trace 你只能猜：是模型慢、工具慢、压缩触发了（08 篇）、降级了（12 篇）、还是工具失败后模型改道绕了远路？

Tracing 把一次运行拆成带父子关系与时间轴的 span 树：

```text
agent.run (trace_id=abc, 3.2s)
├─ context.build (5ms, kept=12 summarized=8)
├─ model.call (1.1s, in=2400 out=180)
├─ tool.weather (300ms)        ┐ 并行
├─ tool.traffic (450ms)        ┘
├─ model.call (900ms, in=3100 out=240)
└─ tool.delete_record (awaiting_approval)
```

一眼能看出：总耗时构成、哪步最慢、token 花在哪轮、卡在审批还是真在跑。Java 对照：这就是 SkyWalking/Zipkin 的分布式链路追踪，只是 span 的粒度从「服务调用」换成「模型轮次与工具执行」。概念完全同构：trace 是一次完整请求，span 是一段有起止的操作，父子关系表达调用嵌套，属性挂业务字段。

### trace_id 贯穿：上下文传递不用层层传参

trace_id 要出现在整次运行的所有日志、指标、错误报告里，排查时按它一搜全齐。传递方式用上下文变量：Python 的 `contextvars`、Java 的 `ThreadLocal` + MDC（日志框架的 Mapped Diagnostic Context）。入口处生成 trace_id 并写入上下文，之后任何层级的代码随手取，不用每个函数签名都加参数；协程/线程切换时上下文自动隔离，不串到别的请求。配套代码用两个 `ContextVar` 存 trace_id 与当前 span_id，运行结束 reset 还原——还原这步不能省，上下文残留会让下一个请求的日志挂上上一个 trace_id，排查时越查越乱。

03 篇的 request_id 与 trace_id 是一回事的两个名字：对外响应带 request_id 供用户报障，对内 trace 用同一值。两套 id 并存又不对齐，是可观测性最常见的自伤。

### span 设计：粒度、属性、状态

粒度原则：**一次外部调用一个 span**——模型调用、工具执行、检索、摘要生成、审批等待。纯内存计算不建 span（上下文组装这种毫秒级且每轮都跑的，可建轻量 span 挂计数属性，如上图）。span 太细，trace 体积爆炸且噪声淹没信号；太粗，定位不到问题。

每个 span 挂属性（attributes），Agent 场景的标准字段：

| span | 关键属性 |
|---|---|
| model.call | 模型名、输入/输出 token、本轮成本（12 篇）、是否降级 |
| tool.* | 工具名、终态（completed/failed/skipped）、错误码 |
| context.build | 保留/摘要/丢弃/截断计数、总 token（08 篇组装报告） |
| approval.wait | 审批 id、等待时长、批准人、结果（11 篇） |
| memory.recall | 各层命中数、召回片段数（09 篇） |

状态只有 ok/error 两态加错误类型。工具失败被收容回填模型（02 篇）时，span 标 error 但运行继续——trace 里能看到「这步挂了、模型改道了」的完整故事，而不是只剩最终成功结果。异常原文不进 span 属性（可能含敏感信息），只记错误类型与稳定错误码，和日志纪律一致。

### 汇总与指标：从单次 trace 到全局健康

单次 trace 解决「这一次为什么慢/错」，指标解决「整体健康吗」：

- **耗时分位数**：agent.run 总耗时、model.call 耗时、tool 耗时分别看 p50/p95，只看平均会被长尾骗；
- **token 与成本**：按模型/用户/天聚合（12 篇账本的指标面），预算水位与熔断次数告警；
- **失败率**：工具失败率、审批拒绝率、注入扫描命中率（13 篇）、降级率——这些率突然变化就是事故或攻击信号；
- **步数分布**：每轮运行的模型调用轮数分布，步数普遍变多说明提示词或工具设计在退化。

汇总逻辑配套代码 `summary()` 演示了最小版：span 数、错误数、token 总量、最慢一步。生产把 span 导出到 OpenTelemetry 兼容后端（Jaeger/Tempo/云厂商 APM），指标进 Prometheus 类系统；导出格式用标准协议，不要自创格式把自己锁死。

### 脱敏与采样：trace 的两条安全纪律

- **脱敏**：span 属性进 trace 前过敏感键过滤（api_key、password、authorization 等直接替换为已脱敏标记），参数值默认不进属性，只记键名与计数。trace 系统通常权限比生产库宽松，原始参数进 trace 等于把数据复制到一个管控更弱的地方。配套代码在 span 创建时统一过滤，不靠每个调用点自觉。
- **采样**：全量 trace 在高流量下成本可观。采样策略：错误 trace 全保留、慢 trace 全保留、正常 trace 按比例抽。绝不能无差别随机丢弃到连错误都丢——排查时最需要的恰是出事那次。采样率与保留期写进配置，成本与可排查性显式权衡。

<details class="fold-quote"><summary>补充：日志、指标、trace 三者怎么分工</summary>

- **日志**（logging）：离散事件，回答「发生了什么」；结构化 JSON 带 trace_id、span_id、事件类型、错误码，不记参数值。
- **指标**（metrics）：聚合数字，回答「整体怎么样」；计数器与直方图，用于告警与趋势。
- **Trace**：单次运行的树形时间轴，回答「这一次为什么慢/错、卡在哪一步」。

三者靠 trace_id 对齐：告警（指标异常）→ 找异常时段的 trace → 看 span 定位步骤 → 按 trace_id 搜日志看细节。缺任何一环，排查链就断一截。本项目 `app/observability/` 下 logging/context/metrics/tracing 四个模块正好对应这套分工。

</details>

## 动手任务

在 `app/` 上分步实现（先跑配套代码看清形状，再落项目）：

1. 跑示例：`python agent-lab/14-tracing-observability/main.py`；看导出 JSON 的 span 树结构与汇总数字，确认脱敏与错误标记。
2. `app/observability/context.py`：trace_id/span_id 上下文变量，入口生成、结束还原；与 03 篇 request_id 对齐为同一个值并回写响应头。
3. `app/observability/tracing.py`：span 上下文管理器（自动父子挂接、耗时、异常标 error 并上抛、属性脱敏过滤），导出结构化 JSON。
4. `app/agent/loop.py`：每轮模型调用、每个工具执行、上下文组装、审批等待各建 span，属性按上表挂（token、成本、终态、计数）。
5. `app/observability/logging.py`：结构化日志自动带 trace_id/span_id，事件与错误码规范，不记参数值。
6. `app/observability/metrics.py`：耗时分位数、token/成本聚合、工具失败率、降级/熔断/注入命中计数；关键指标设告警阈值。
7. 采样与导出：错误/慢 trace 全保留、正常按比例采样；导出走 OpenTelemetry 兼容格式（或先落文件/数据库，接口留标准形状）。

## 代码示例

节选自 `agent-lab/14-tracing-observability/main.py` 的 span 核心：

```python
    @contextmanager
    def span(self, name: str, **attributes):
        """开一个 span：自动挂到当前父 span 下，异常时标 error 并上抛。

        失败显形：异常不吞，span 记 status=error 与错误类型，
        调用方该处理还处理，事后能从 trace 树定位是哪一步挂的。
        """
        safe_attrs = {k: ("[已脱敏]" if k in SENSITIVE_KEYS else v)
                      for k, v in attributes.items()}
        current = Span(span_id=uuid.uuid4().hex[:8],
                       parent_id=self._stack[-1].span_id if self._stack else "",
                       name=name, started_at=time.perf_counter(),
                       attributes=safe_attrs)
        if self._stack:
            self._stack[-1].children.append(current)
        else:
            self.roots.append(current)
        trace_token = _current_trace.set(self.trace_id)
        span_token = _current_span.set(current.span_id)
        self._stack.append(current)
        try:
            yield current
        except Exception as exc:
            current.status = "error"
            current.attributes["error_type"] = type(exc).__name__
            raise
        finally:
            current.duration_ms = round(
                (time.perf_counter() - current.started_at) * 1000, 3)
            self._stack.pop()
            _current_trace.reset(trace_token)
            _current_span.reset(span_token)
```

汇总（同文件）：

```python
    def summary(self) -> dict:
        """汇总整棵树：span 数、错误数、token 总量、最慢一步。"""
        flat: list[Span] = []

        def walk(span: Span) -> None:
            flat.append(span)
            for child in span.children:
                walk(child)

        for root in self.roots:
            walk(root)
        slowest = max(flat, key=lambda s: s.duration_ms) if flat else None
        return {
            "trace_id": self.trace_id,
            "spans": len(flat),
            "errors": sum(1 for s in flat if s.status == "error"),
            "input_tokens": sum(s.attributes.get("input_tokens", 0)
                                for s in flat),
            "output_tokens": sum(s.attributes.get("output_tokens", 0)
                                 for s in flat),
            "slowest": slowest.name if slowest else None,
        }
```

注意异常处理：span 标 error 后**上抛**不吞，收容是调用方（02 篇失败收容）的事，tracing 只负责留痕。脱敏在 span 创建入口统一做，调用点传了敏感键也不会漏进 trace。

## 验收标准

- [ ] 示例断言全过：`python agent-lab/14-tracing-observability/main.py` 输出断言通过；
- [ ] 一次运行的 span 树父子关系正确：根 span 为 agent.run，模型/工具 span 为其子节点，parent_id 对齐；
- [ ] trace_id 在运行内随处可取且一致，运行结束后上下文还原，不串到下一个请求；
- [ ] 汇总数字正确：span 数、错误数、输入/输出 token 总量、最慢一步与构造场景一致；
- [ ] 工具失败 span 标 error 带错误类型，运行整体继续完成（失败收容与留痕并存）；
- [ ] 敏感属性（api_key 等）在导出 JSON 中为脱敏标记，原文不出现；
- [ ] 导出 JSON 可解析，含 trace_id 与完整 span 树（耗时、状态、属性、子节点）；
- [ ] 日志带 trace_id 可与 trace 对齐检索；指标含耗时分位数与失败率；
- [ ] `.venv/bin/python -m pytest -q` 全绿。

## 常见坑

- 只打日志不做 trace，多轮多工具运行慢在哪一步全靠猜；
- trace_id 与 request_id 两套 id 不对齐，用户报障的 id 查不到 trace；
- 上下文不还原，trace_id 串到下一个请求，日志张冠李戴；
- span 粒度太细（每个小函数一个）体积爆炸，或太粗定位不到问题；
- 工具失败被收容后 span 不标 error，trace 里只剩一片成功；
- 异常原文与参数值进 span 属性，trace 系统成为泄密通道；
- 敏感属性靠调用点自觉脱敏，漏一处全漏，应在入口统一过滤；
- 无差别采样把错误 trace 也丢了，出事那次恰好查不到；
- 自创导出格式锁死自己，不用 OpenTelemetry 等标准协议；
- 只看平均耗时不看 p95，长尾慢请求被平均数掩盖。
