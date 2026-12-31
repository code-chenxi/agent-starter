# 第 4 周：流式响应与错误处理

参考：配套代码 `weekly-lab/week04/main.py`；项目代码在 `app/` 的接口、中间件与流式事件代码，测试在 `tests/test_streaming.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能通过 SSE 流式输出 Agent 的执行过程，而不是等全部跑完才返回；
- 能让请求中间件、Agent Loop、错误日志与工具日志共用同一个请求标识；
- 能在客户端断开时取消正在进行的工作，不做无用功；
- 能让所有地方的错误都用同一种可预期的格式返回；
- 能保证普通接口与流式接口共用同一套循环逻辑，不写两份。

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

## 动手练习

先跑配套示例，看流式事件的最小形态：

```bash
python weekly-lab/week04/main.py
```

示例逐块产出事件：正常时依次是增量事件加 `done`；中途模拟上游出错时，产出明确的 `error` 事件后停止；事件再序列化成 SSE 风格的 `data:` 帧。自己改一处：把出错位置提前到第一块，观察客户端实际收到的事件序列。

项目任务要点：

- 加入请求标识、纯 ASGI 中间件与带关联标识的结构化请求日志；
- 加入带类型的流式事件，普通运行从同一条事件路径推导；
- 用 SSE 分帧提供 `POST /agent/stream`，并处理断开取消；
- 统一 HTTP 与流式两种错误格式；
- 补端到端测试、文档与可运行示例，覆盖帧顺序、超时事件、工具失败、断开取消等路径。

## 常见坑

- 流中途出错只断连接：客户端分不清是网络问题还是业务失败，必须先发 `error` 帧再发 `ok: false` 的 `done`；
- 失败时丢掉已完成步骤：`done` 应保留结构化 `result`，已完成的步骤、模型调用与用量都要留住；
- 普通接口与流式接口各写一套循环：行为迟早漂移，应共用同一条事件路径；
- 客户端断开后继续跑：没人接收还调模型跑工具是浪费，断开要取消生产者任务；
- 各处错误格式不一：HTTP 与流式错误统一 `code`、`message`、`request_id` 三字段；
- 请求标识中途换号：中间件、循环、错误与工具日志必须共用同一个 `request_id`，否则日志串不起来。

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
