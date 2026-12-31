# 阶段 3 Agent 开发 · 03：流式响应 SSE

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`agent-lab/03-streaming-sse/main.py`（纯标准库，`python agent-lab/03-streaming-sse/main.py`）。项目落点：`app/api/sse.py`、`app/api/streaming.py`、`app/agent/models.py`、`app/observability/context.py`。项目记录：[WEEK4 流式响应与错误处理](../../../weekly/WEEK4.md)——本节含该周全部任务与验收要点。阶段 1 对应节：`../stage1/43-stream-json-lines.md`、`44-server-sent-events.md`。

## 本节目标

- 能通过 SSE 流式输出 Agent 的执行过程，而不是等全部跑完才返回；
- 能让请求中间件、Agent Loop、错误日志与工具日志共用同一个请求标识；
- 能在客户端断开时取消正在进行的工作，不做无用功；
- 能让所有地方的错误都用同一种可预期的格式返回；
- 能保证普通接口与流式接口共用同一套循环逻辑，不写两份。

## 这篇学什么

Agent 任务可能跑几十秒：调模型、调工具、再调模型。普通接口让用户对着空白等，流式接口把过程逐帧推出：开始了、在调哪个工具、工具结果、回答逐块、完成。SSE（Server-Sent Events）是单向推送的简单协议：HTTP 响应不结束，服务端按 `event:`/`data:` 帧格式持续写。这一节的关键设计不是帧格式本身，而是「事件是唯一事实来源」：循环产出类型化事件序列，流式接口逐帧发送、普通接口收齐拼装，两条出口同源，行为不会漂移。

## 概念讲解

### 类型化事件：一条路径，两种出口

`app/agent/models.py` 的 `AgentEvent` 是事件契约；`AgentLoop.stream()` 产出事件序列，`AgentLoop.run()` 收齐同一序列拼出 `AgentRunResult`。`POST /agent` 与 `POST /agent/stream` 因此共用循环逻辑——普通与流式各写一套循环，行为迟早漂移。帧序固定五类：`status`（开始，带 request_id 与上限）→ `tool_call` → `tool_result`（可多轮）→ `token`（回答分块）→ `done`（带结构化 result）。注意 token 分块切的是完整回答，不是模型逐 token 实时生成，延迟特征不同，对外说明不要混淆。

### SSE 帧格式：编解码只有一处

`app/api/sse.py` 的 `format_sse(event)` 与 `parse_sse(text)` 是唯一编解码点：`event: <类型>\ndata: <单行 JSON>\n\n`。JSON 必须单行编码（`json.dumps` 保证），手拼字符串把多行文本塞进 `data:` 会破帧。响应头要关代理缓冲（`X-Accel-Buffering: no`、`Cache-Control: no-cache`），否则帧被代理攒齐才下发，流式退化成一次性响应。示例演示帧序、编解码往返与两种出口同源。

### 流中出错：先发 error 帧，再发 done

流开始后响应头已发出，状态码改不了，中途失败只能用事件表达：先发 `error` 帧（三字段 `code/message/request_id`，与 HTTP 错误信封同形，见阶段 2 第 06 节），再发 `ok: false` 的 `done`，且 done 保留已完成步骤、模型调用与用量——失败时丢掉已完成信息，客户端与排障都无从下手。只断连接不发 error，客户端分不清网络问题还是业务失败。客户端设计要按这个前提分支：HTTP 状态码只管流开始前的失败，流内失败看 error/done。

### 断开取消：没人看就停工

`app/api/streaming.py` 的 `stream_with_disconnect()` 用 `asyncio.Queue` 解耦生产者（循环任务）与消费者（发送协程），并监听断开：客户端断开则取消生产者任务，取消一路传到模型调用与工具执行（第 07 节的取消传播），并落终态。只停消费者不取消生产者，后台还在调模型跑工具，既费钱又可能落副作用。断开要记日志且进程继续服务，测试 `test_disconnect_cancels_the_model_producer` 盯着这条。

### request_id：一次请求一条链

`app/observability/context.py` 的 contextvar 绑定 request_id：中间件生成或校验客户端传入的 `X-Request-ID`（`normalize_request_id()` 防超长/控制字符污染），循环、工具日志、错误信封、SSE 首帧共用同一个号。中途换号日志就串不起来。任务落库后还有 task_id 与之关联，事后按任一号码都能查（第 04、07 节）。

## 动手练习

1. 跑示例看完整帧文本；把 fail 路径的帧序与正常路径对照，说清客户端怎样分支。
2. 用 curl 调 `POST /agent/stream` 跑 multi 任务看帧序，中途 Ctrl-C 停掉，再看服务日志的断开记录。
3. 读 `stream_with_disconnect()`，标出生产者、消费者、断开检测、取消收尾四段。
4. 构造流中超时与坏输入两种失败，确认 HTTP 与流式错误都是三字段且 request_id 一致。

## 常见坑

- 流中途出错只断连接，不发 error 帧；失败时丢掉已完成步骤。
- 普通与流式各写一套循环，行为漂移；共用事件路径。
- 客户端断开后继续跑；只停消费者不取消生产者。
- 各处错误格式不一；请求标识中途换号。
- 忘记关代理缓冲，帧被攒齐才下发。
- `data:` 里塞多行未转义文本，手拼帧破格式；编解码只放一处。
- 流开始后还想改状态码；把回答切块当模型逐 token 流对外承诺。
- 客户端传的 `X-Request-ID` 不校验直接用。

## 验收（含原 WEEK4 任务与验收要点）

原任务：①请求标识、纯 ASGI 中间件、结构化请求日志；②带类型流式事件，普通运行从同一事件路径推导；③SSE 分帧 `POST /agent/stream` 与断开取消；④统一 HTTP 与流式错误格式；⑤端到端测试、文档与示例。项目记录见 [WEEK4](../../../weekly/WEEK4.md)（验收 80 passed）。

自测验收：

- [ ] 客户端按顺序收到 status、tool_call、tool_result、token、done 五类帧，不等全部跑完；
- [ ] 帧名与 JSON 字段机器可读，`parse_sse` 无损解析；
- [ ] `POST /agent` 保持可用且与流式结论一致（同输入对照）；
- [ ] 断开取消生产者并记日志，进程继续服务；
- [ ] HTTP 与流式失败都是 code/message/request_id；
- [ ] 中间件、循环、错误、工具日志共用同一 request_id；
- [ ] 示例断言全过。
