# OpenTelemetry 可观测性（清单 阶段2 22-opentelemetry）

官方：https://fastapi.tiangolo.com/advanced/opentelemetry/
示例：`examples/stage2/22_opentelemetry.py`（本地模拟，未真连 collector）

## 1. 它解决什么问题
日志回答「发生了什么」，指标回答「整体多慢/错多少」，trace 回答「这一次请求为什么慢、卡在哪一跳」。Agent 应用一次请求要调模型、可能连环调工具，任何一跳慢都会拖住整体；没有 trace 只能靠日志时间戳人肉拼。OpenTelemetry（OTel）是厂商中立的标准：埋点一次，数据可发往 Jaeger、Grafana Tempo、各云厂商 APM，不被某家 SDK 绑死。

## 2. 核心概念
- **Trace**：一次端到端请求的全过程，由唯一 trace_id 标识。
- **Span**：trace 里的一段操作，有名字、起止时间、状态、属性（key-value），span 之间有父子关系形成树。
- **上下文传播**：跨进程时把 trace_id/span_id 放进 HTTP 头 `traceparent`（格式 `00-<trace_id>-<span_id>-01`），下游接着建子 span，链就不断。
- **Exporter / Collector**：span 在进程内产生后由 exporter 发出，通常先到本地 collector 再转发后端存储和查询。

## 3. FastAPI 接入方式
官方文档两条路线：
1. 零代码：装 `opentelemetry-distro` + exporter，用 `opentelemetry-instrument uvicorn app:app` 启动，自动给 FastAPI 等库埋点。
2. 代码内：`FastAPIInstrumentor().instrument_app(app)`，并自己配 TracerProvider 与 exporter。
新版 FastAPI 还带原生 telemetry 配置入口（`FastAPI(telemetry={...})`），但底层仍是 OTel 体系，概念不变。本机环境只有 opentelemetry-api、没有 sdk 和 exporter，所以示例没有真埋点，而是用中间件手动模拟：解析 traceparent、计时、收集 span 字典、回写 x-trace-id。真接入时把这段换成 instrumentor 即可，业务代码不用动。

## 4. 手动 span：业务细节靠自己
自动埋点只知道「POST /agent 200 耗时 3s」，不知道 3s 花在模型还是工具。关键段手动开 span：
```python
from opentelemetry import trace
tracer = trace.get_tracer(__name__)

with tracer.start_as_current_span("llm.call") as span:
    span.set_attribute("model", settings.model_name)
    span.set_attribute("tokens.total", usage.total)
    ...
```
属性只放可公开的元数据：模型名、token 数、工具名、状态码。prompt 全文、用户数据、密钥不要进 span——trace 后端通常权限宽、保留久。

## 5. 采样与成本
全量 trace 在高流量下成本可观，生产常用采样（head-based 按比例、tail-based 按错误/慢请求保留）。学习阶段和本项目这种低流量，全量即可。先想清楚「出问题时我需要哪几跳的信息」，再决定埋点粒度，避免 span 爆炸。

## 6. 联系本项目
第 2 周后 `/agent` 链路：请求 span → 模型调用 span（带 model、tokens、首 token 延迟）→ 每个工具一个 span（带工具名、成败）。排障时按 trace_id 一查就知道慢在模型还是某个工具。响应头回 `x-trace-id`（示例已模拟），用户报问题时给这个 id 就能定位，不用复现。

## 7. 与日志、指标的分工
三者别互相替代：日志记事件细节（但带上 trace_id 才能和链路互查），指标看聚合趋势（QPS、错误率、P99），trace 看单次请求内部结构。落地顺序建议：先结构化日志带 trace_id，再自动埋点出 trace，最后按需补手动 span 和业务指标。一上来全套铺满，维护成本先爆。

## 8. 本地怎么验证埋点
不接后端也能验证：用内存 exporter（sdk 的 InMemorySpanExporter）把 span 收下来断言名字和父子关系——但本机没装 sdk，所以示例退而用中间件模拟收集 span 字典，验证的是「trace_id 传播+计时+回写」这条逻辑。真装 sdk 后，把模拟收集换成内存 exporter，断言方式不变。注意区分：模拟验证的是自己的逻辑，不是 OTel 管道本身通了。

## 9. 命名与属性规范
span 名字要低基数：用路由模板 `POST /agent` 而不是带具体 id 的 URL，否则后端聚合直接爆炸。属性同样控制基数：model、tool、status 这类枚举可以，user_id、完整 prompt 不行（既是基数问题也是隐私问题）。OTel 有语义约定（semantic conventions）规定常用属性名，跟着用，后端查询和告警模板都省事。

## 10. 手动 span 的完整形态
```python
from opentelemetry import trace

tracer = trace.get_tracer("agent")

async def run_agent(text: str):
    with tracer.start_as_current_span("agent.run") as span:
        span.set_attribute("input.length", len(text))
        with tracer.start_as_current_span("llm.call") as llm_span:
            result = await call_llm(text)
            llm_span.set_attribute("tokens.total", result.usage.total)
        if result.tool:
            with tracer.start_as_current_span(f"tool.{result.tool}"):
                return await run_tool(result)
        return result
```
父子关系靠上下文自动嵌套，不用手动传 span。异常时 span 会自动记 exception 事件并标错误状态，前提是异常穿过 with 往外抛；把异常吞掉又不记录，trace 里就是一片绿，排障时最坑。

## 11. 成本与隐私清单
上线前逐项确认：采样率定了没、span 属性有没有 prompt/密钥/个人信息、trace 后端谁能看、保留多久、trace_id 有没有回写响应头和日志。五项有一项没定，就先别开全量。

## 12. 从模拟到真接入的迁移路径
1. 装 sdk 与 OTLP exporter，配 TracerProvider 指向本地 collector（如 Jaeger all-in-one）。
2. 用 FastAPIInstrumentor 或 opentelemetry-instrument 替换示例的手动中间件。
3. 保留 x-trace-id 回写与业务手动 span，删掉模拟收集逻辑。
4. 本地发一次请求，在 Jaeger UI 按 trace_id 查到完整链路，才算真通。
每一步都可独立验证，不要一次性全换完再猜哪步坏了。

## 13. 先埋哪三跳
请求入口、模型调用、工具执行——本项目先埋这三跳就够定位绝大多数慢/错问题，其余等真有排障需求再加。

## 常见坑
- 只装 api 不装 sdk/exporter，以为埋了其实什么都没记录。
- span 属性塞敏感数据，等于把密钥抄进另一套系统。
- 异步代码里手动传 context 搞错，span 父子关系断裂（优先用自动埋点+`start_as_current_span`）。
- 把 trace 当日志用，事无巨细全埋，成本和噪音一起爆。

## 本章自检
- [ ] 能解释 trace/span/traceparent 三者关系
- [ ] 能说清零代码与代码内两种接入的区别
- [ ] 能列出本项目该手动埋的 span 及各自属性（且不含敏感数据）
