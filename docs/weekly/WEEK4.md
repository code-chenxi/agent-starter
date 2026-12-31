# 第 4 周：流式响应与错误处理

参考：配套代码 `agent-lab/03-streaming-sse/main.py`；项目代码在 `app/` 的接口、中间件与流式事件代码，测试在 `tests/test_streaming.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能通过 SSE 流式输出 Agent 的执行过程，而不是等全部跑完才返回；
- 能让请求中间件、Agent Loop、错误日志与工具日志共用同一个请求标识；
- 能在客户端断开时取消正在进行的工作，不做无用功；
- 能让所有地方的错误都用同一种可预期的格式返回；
- 能保证普通接口与流式接口共用同一套循环逻辑，不写两份。

## 这周学什么

对照路线第 4 周：让 Agent 通过 API 持续返回执行过程，而不是等全部跑完。知识点清单如下，本周不改循环逻辑，只给它加一个流式出口和一套统一的错误与日志纪律。

| 知识点 | 要弄清的问题 | 在本项目里的落点 |
|---|---|---|
| FastAPI `StreamingResponse` | 响应怎样边产出边发送，而不是攒齐再发 | `app/main.py` 的 `agent_stream` 路由 |
| Server-Sent Events（SSE） | 帧格式长什么样，客户端怎样分帧解析 | `app/api/sse.py` 的 `format_sse` 与 `parse_sse` |
| 流式响应格式 | 事件类型怎样约定且保持稳定 | `AgentEvent` 与六类事件名 |
| 客户端断开连接 | 没人接收时怎样及时停工 | `app/api/streaming.py` 的 `stream_with_disconnect` |
| 异步生成器 | 事件序列怎样用 `async for` 逐个产出与消费 | `AgentLoop.stream`、`AgentService.stream` |
| 请求取消 | 取消信号怎样传到生产者任务 | `producer.cancel()` 与断开日志 |
| 统一错误响应 | HTTP 错误与流中错误怎样共用一套字段 | `app/core/errors.py` 的 `ErrorSpec` 与错误处理注册 |
| 结构化日志 | 一次请求的日志怎样串成一条链 | `RequestContextMiddleware` 与 `request_id` 绑定 |

路线实际任务共七步：保留普通 `/agent`、新增 `/agent/stream`、SSE 发送状态或文本事件、约定事件类型、处理模型与工具失败、处理客户端断开、为请求设关联 ID。本周任务 W04-T01 至 T05 按「标识与中间件、类型化事件、SSE 接口与断开、统一错误、测试文档」的顺序落地。六类事件名是 `status`、`tool_call`、`tool_result`、`token`、`error`、`done`，客户端按事件名分支，不解析文本猜状态。

## 概念讲解

### 请求标识：一次请求一条链

每个请求分配一个 `request_id`，由纯 ASGI 中间件统一处理，并输出带关联标识的结构化请求日志。关键是全程同一个标识：请求中间件、Agent Loop、错误日志、工具日志都用它，排查时凭一个标识就能把一次请求的全部记录串起来。客户端也可以通过 `X-Request-ID` 请求头传入自己的标识，方便和前端日志对账。

### 类型化事件：一条路径，两种出口

流式输出先定义带类型的事件，普通（非流式）运行也从同一条事件路径推导出来。也就是说，循环只产出一种事件序列：流式接口把事件逐个发给客户端，普通接口把事件收齐后拼成完整响应。逻辑只有一份，两个接口的行为不会漂移，改循环时不用在两处同步。

### SSE 帧格式：事件名加 JSON 数据

`POST /agent/stream` 用 SSE（Server-Sent Events）分帧发送：每帧由 `event:` 行给出事件名、`data:` 行给出 JSON 数据，帧与帧之间空行分隔。客户端按顺序收到 `status`、`tool_call`、`tool_result`、`token`、`done` 五类帧。事件名与 JSON 数据保持稳定且机器可读，客户端可以按事件名分支处理，不用猜文本内容。

```text
event: status
data: {"stage":"started","request_id":"...","max_steps":6}

event: tool_call
data: {"step":1,"tool_call_id":"call_1","tool":"calculator","arguments":{"expr":"23*4"}}

event: tool_result
data: {"step":{"step":1,"tool":"calculator","status":"completed","result":"92"}}

event: token
data: {"text":"..."}

event: done
data: {"ok":true,"result":{"content":"...","steps":[]}}
```

### 流中出错：先发 error 帧，再发 done

流式响应一旦开始发送，HTTP 状态码已经发出去了，中途失败不能再靠状态码表达，必须在流里明确发一个 `error` 事件，而不是把连接悄悄断掉让客户端猜。`error` 事件携带与普通错误相同的三字段：

```json
{
  "error": {
    "code": "MODEL_TIMEOUT",
    "message": "模型请求超时，请稍后重试",
    "request_id": "..."
  }
}
```

`error` 之后跟一帧 `done`，其中 `ok: false`。对于工具步骤失败、步数上限这类领域失败，以及已有步骤完成之后才发生的模型失败，`done` 里保留结构化的 `result`，这样客户端与持久化的执行记录都能留住已完成的步骤、模型调用次数与 token 用量，不因为最后一步失败就把前面的成果全丢掉。

### 统一错误格式：三字段走天下

HTTP 错误与流式错误统一用 `code`、`message`、`request_id` 三字段。非流式错误把这三字段放在顶层 `error` 对象里，流式错误放在 `error` 事件里。`code` 给程序分支，`message` 给人看，`request_id` 给排查对账。格式处处一致，客户端只需要写一套错误处理。校验错误、404、意外的 500 也都收容进这套格式，不把框架默认错误页或原始异常漏出去。

### 断开取消：没人看就停工

客户端断开流连接时，取消生产者任务，而不是把没人接收的工作做完。流式执行可能还要调模型、跑工具，客户端已经走了，继续跑只是浪费。取消后记录 `agent.stream.disconnected` 日志，事后能看出这次运行是被断开终止的，而不是正常结束或出错。

### 事件是唯一事实来源，两个接口只是两种消费方式

`app/agent/models.py` 的 `AgentEvent` 只有两个字段：`type`（限定为 `status`、`tool_call`、`tool_result`、`token`、`error`、`done` 六类）与 `data`。循环 `AgentLoop._stream` 只产出事件序列；普通接口走 `AgentLoop.run`，把事件消费完、取 `done` 里的 `result` 校验成 `AgentRunResult`；流式接口把同一序列逐帧发给客户端。`AgentService.stream` 在中间做一层翻译：循环正常结束就透传，运行带失败步骤或步数超限时，先发一帧 `error`、再发 `ok: false` 的 `done` 并保留结构化 `result`。因为逻辑只有一份，两个接口对同一输入的结论必然一致，不会出现「流式成功、普通失败」的漂移。

`token` 事件来自最终回答的分块：`app/agent/runtime.py` 的 `chunk_text` 把完整文本切成小块逐个产出。注意它切的是已生成的完整回答，不是模型逐 token 生成的实时流——本周的流式价值在「执行过程可见」（工具调用与结果实时到达），文本分块只是把出口形状先立好。

### SSE 帧的编解码只有一处

`app/api/sse.py` 的 `format_sse(event)` 把事件编码成 `event:` 行加 `data:` 行再加空行，`parse_sse(text)` 是它的逆操作，测试用它把响应文本解析回帧序列断言顺序。编解码收在一处的好处是格式只有一个定义：改帧格式只改这里，生产代码与测试不会各写一套。`app/main.py` 的 `agent_stream` 用 `StreamingResponse` 返回，媒体类型为 `text/event-stream`，并带 `Cache-Control: no-cache` 与 `X-Accel-Buffering: no` 两个头，防止代理把流攒起来缓冲——缓冲了就不是流式了。

### 断开检测：生产者与消费者解耦

`stream_with_disconnect`（`app/api/streaming.py`）把事件流放进一个生产者任务、经 `asyncio.Queue` 转交消费者；消费者每轮先查 `request.is_disconnected()`，断开就 `producer.cancel()`、等它收尾、记 `agent.stream.disconnected` 日志后返回。为什么要绕一层队列：直接 `async for` 消费事件流时，卡在等下一个事件上就没机会查断开状态；队列加轮询让「等事件」和「查断开」能同时进行。取消是协作式的：生产者正在调模型或跑工具时收到 `CancelledError` 就停下，不再为没人看的请求继续烧 token。

### request_id 怎样贯穿全程

`app/observability/middleware.py` 的 `RequestContextMiddleware` 是纯 ASGI 中间件：请求进来时用 `normalize_request_id` 处理客户端传的 `X-Request-ID`（不合法就换成新生成的），用 `set_request_id` 把它绑进上下文，响应时再把同一个标识写回响应头。循环层 `AgentLoop.stream` 用 `bind_request_id` 保证整段流式执行期间标识不变，错误处理 `app/core/error_handlers.py` 的三个 handler（HTTP 异常、校验异常、意外异常）都从上下文取同一个标识填进错误信封。于是中间件日志、循环日志、工具日志、错误响应共用一个号，排查时按号过滤就能还原整次请求。

### 错误信封的构造只有一处

`app/core/errors.py` 的 `ErrorSpec` 是冻结数据类，含 `status_code`、`code`、`message` 三字段；`to_detail` 给出 `code` 与 `message`，`to_envelope(request_id)` 拼出顶层错误对象，`to_http_exception` 转成 FastAPI 的 `HTTPException`。非流式错误走信封、流式错误把同一组字段放进 `error` 事件，字段定义只此一处，两种出口不可能写岔。校验错误、404、意外 500 由 `register_error_handlers` 注册的 handler 统一收容，框架默认错误页与原始异常文本不会漏到客户端。

## 动手练习

先跑配套示例，看流式事件的最小形态：

```bash
python agent-lab/03-streaming-sse/main.py
```

示例逐块产出事件：正常时依次是增量事件加 `done`；中途模拟上游出错时，产出明确的 `error` 事件后停止；事件再序列化成 SSE 风格的 `data:` 帧。自己改一处：把出错位置提前到第一块，观察客户端实际收到的事件序列。

项目任务要点：

- 加入请求标识、纯 ASGI 中间件与带关联标识的结构化请求日志；
- 加入带类型的流式事件，普通运行从同一条事件路径推导；
- 用 SSE 分帧提供 `POST /agent/stream`，并处理断开取消；
- 统一 HTTP 与流式两种错误格式；
- 补端到端测试、文档与可运行示例，覆盖帧顺序、超时事件、工具失败、断开取消等路径。

分步练习（配套示例 与项目任务一一对应）：

1. **先跑最小示例**：`python agent-lab/03-streaming-sse/main.py`。读 `stream_events` 与 `to_sse`：正常时事件序列是增量加 `done`，`fail_at` 处改为产出 `error` 后停止。再把 `fail_at` 改到 0，预测客户端实际收到的序列并验证。
2. **对照真实帧序**：启动服务，用运行与验证里的 curl 发 multi 任务，把收到的帧按顺序列出来，逐帧对照五类正常帧的次序，并指出每帧由哪一层产出（循环、服务层还是 SSE 编码）。
3. **验证两接口一致**：同一输入分别发 `/agent` 与 `/agent/stream`，比较普通响应的 `steps` 与结果和流式 `done` 帧里的 `result` 是否一致，体会「一条事件路径、两种出口」。
4. **走一遍断开路径**：流进行中停掉 curl，再看服务日志里有没有 `agent.stream.disconnected` 且 `request_id` 与请求头传的一致；对照 `tests/test_streaming.py` 的 `test_disconnect_cancels_the_model_producer` 怎样在测试里模拟断开。
5. **触发流中错误**：读 `test_sse_model_failure_uses_the_uniform_error_envelope` 与 `tests/test_agent_loop.py` 的 `test_service_stream_maps_model_timeout_to_error_and_done`，确认失败时先 `error` 后 `done`、`done` 里 `ok: false` 且已完成步骤保留。
6. **核对错误格式统一**：分别触发校验错误（纯空白）、404（未知路径）、工具失败，检查三处响应都是 `code`、`message`、`request_id` 三字段；跑 `.venv/bin/python -m pytest tests/test_streaming.py -q` 收口。

## 常见坑

- 流中途出错只断连接：客户端分不清是网络问题还是业务失败，必须先发 `error` 帧再发 `ok: false` 的 `done`；
- 失败时丢掉已完成步骤：`done` 应保留结构化 `result`，已完成的步骤、模型调用与用量都要留住；
- 普通接口与流式接口各写一套循环：行为迟早漂移，应共用同一条事件路径；
- 客户端断开后继续跑：没人接收还调模型跑工具是浪费，断开要取消生产者任务；
- 各处错误格式不一：HTTP 与流式错误统一 `code`、`message`、`request_id` 三字段；
- 请求标识中途换号：中间件、循环、错误与工具日志必须共用同一个 `request_id`，否则日志串不起来。

- 忘记关代理缓冲：不带 `X-Accel-Buffering: no` 等头，帧可能被代理攒齐才下发，流式退化成一次性响应；
- `data:` 行里塞多行未转义文本：JSON 必须单行编码，`format_sse` 用 `json.dumps` 保证这一点，手拼字符串容易破帧；
- 断开只停消费者、不取消生产者：后台还在调模型跑工具，`stream_with_disconnect` 的收尾里必须取消未完成的 producer；
- 流开始后还想改状态码：响应头已发出，中途失败只能用 `error` 事件表达，设计客户端时要按这个前提分支；
- `token` 分块当成模型实时生成：本周切的是完整回答，延迟特征与真逐 token 流不同，对外说明时不要混淆；
- 客户端传的 `X-Request-ID` 不校验直接用：超长或含控制字符的标识会污染日志与响应头，必须先过 `normalize_request_id`。

## 本周任务

- [x] W04-T01（[Issue #87](https://github.com/code-chenxi/agent-starter/issues/87) /
  [PR #92](https://github.com/code-chenxi/agent-starter/pull/92)）加入请求标识、纯 ASGI 中间件与带关联标识的结构化请求日志。
- [x] W04-T02（[Issue #88](https://github.com/code-chenxi/agent-starter/issues/88) /
  [PR #93](https://github.com/code-chenxi/agent-starter/pull/93)）加入带类型的流式事件，普通运行从同一条事件路径推导。
- [x] W04-T03（[Issue #89](https://github.com/code-chenxi/agent-starter/issues/89) /
  [PR #94](https://github.com/code-chenxi/agent-starter/pull/94)）以 SSE 分帧提供 `POST /agent/stream`，并处理断开取消。
- [x] W04-T04（[Issue #90](https://github.com/code-chenxi/agent-starter/issues/90) /
  [PR #95](https://github.com/code-chenxi/agent-starter/pull/95)）统一 HTTP 与流式两种错误格式。
- [x] W04-T05（[Issue #91](https://github.com/code-chenxi/agent-starter/issues/91) /
  [PR #96](https://github.com/code-chenxi/agent-starter/pull/96)）补端到端测试、文档与可运行示例。

## 验收清单

- [x] 客户端按顺序收到 `status`、`tool_call`、`tool_result`、`token`、`done` 五类 SSE 帧。
- [x] SSE 帧名与 JSON 数据稳定且机器可读。
- [x] `POST /agent` 保持可用，并共用同一套循环逻辑。
- [x] 断开流连接会取消生产者，而不是把没人用的工作做完。
- [x] HTTP 与流式失败都使用 `code`、`message`、`request_id`。
- [x] 请求中间件、Agent Loop、错误日志与工具日志共用同一个请求标识。

## 验收标准

| 路线验收项 | 判定标准 | 证据 |
|---|---|---|
| 逐段接收流式内容 | 客户端按顺序收到五类帧，不等全部跑完 | `test_sse_endpoint_emits_stable_frames_in_execution_order` + curl 实测 |
| SSE 事件格式稳定 | 帧名与 JSON 字段机器可读，`parse_sse` 能无损解析 | 帧序用例与编解码单点定义 |
| 普通接口仍然可用 | `/agent` 行为不变且与流式结论一致 | 两接口同输入对照 + 全量回归 |
| 断开不崩服务 | 断开取消生产者并记日志，进程继续服务 | `test_disconnect_cancels_the_model_producer` |
| 错误响应统一结构 | HTTP 与流式失败都是 `code`、`message`、`request_id` | 超时、工具失败、校验、404、500 各路径用例 |
| 日志关联一次请求 | 中间件、循环、错误、工具日志共用同一 `request_id` | 请求日志关联用例 + 手工按号过滤 |

验收时全量 80 passed、全程离线。复核时把「帧序、断开、错误」三条路径各手工走一遍：正常 multi 任务看帧序，中途停 curl 看断开日志，坏输入与超时看错误信封。三条都对上，流式出口才算立稳。

## 运行与验证

```bash
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -H "X-Request-ID: demo-stream-1" \
  -d '{"text":"multi 23*4 -> stream plan"}'
```

流进行中停掉 `curl`，可以走一遍断开路径：生产者任务被取消，并记录 `agent.stream.disconnected` 日志。

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 验证：**80 passed**，全程离线。测试覆盖普通响应、SSE 帧顺序、超时事件、工具失败、断开取消、校验错误、404 响应、意外 500 的收容，以及请求日志关联。

## 小结

本周在第 3 周的循环之上加了流式出口：带类型的事件序列是唯一事实来源，流式接口逐帧发送、普通接口收齐拼装，逻辑不重复。`request_id` 贯穿中间件、循环与各类日志，错误在 HTTP 与流里统一成三字段格式，流中失败先发 `error` 再发带已完成结果的 `done`，客户端断开则取消生产者。到这里，Agent 的执行过程既能实时看见、又能在失败与断开时保持可预期、可追溯。
