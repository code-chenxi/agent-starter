# 03 流式响应 SSE

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/03-streaming-sse/main.py`。项目落点：`app/api/sse.py`、`app/api/streaming.py`、`app/agent/models.py`、`app/observability/context.py`。

## 目标

- Agent 执行过程经 SSE 逐帧推出，不等全部跑完；
- 普通与流式接口共用同一套循环逻辑；
- 客户端断开即取消后台工作；
- 全程同一 request_id，错误格式统一。

## 必要概念

### 类型化事件：一条路径，两种出口

SSE（Server-Sent Events）是单向推送：HTTP 响应不结束，服务端按帧持续写。关键设计是事件为唯一事实来源：`AgentLoop.stream()` 产出 `AgentEvent` 序列，流式接口逐帧发送，`AgentLoop.run()` 收齐同一序列拼 `AgentRunResult`——两套循环迟早漂移。帧序固定：`status` → `tool_call` → `tool_result`（可多轮）→ `token` → `done`（带结构化 result）。token 切的是完整回答，不是模型逐 token 生成，对外别混淆。

```python
def agent_events(request_id: str, fail: bool = False):
    """事件序列：status → tool_call → tool_result → token → done。"""
    yield "status", {"stage": "started", "request_id": request_id}
    yield "tool_call", {"tool": "calculator", "call_id": "call-1"}
    if fail:
        # 流已开始、状态码改不了：失败用 error 事件表达，
        # done 保留已完成信息且 ok=false，客户端据此分支
        yield "error", {"code": "MODEL_TIMEOUT", "message": "模型超时",
                        "request_id": request_id}
        yield "done", {"ok": False, "completed_steps": 0}
        return
    yield "tool_result", {"call_id": "call-1", "result": "101"}
    for chunk in ("结果", "是 101"):  # 完整回答切块 ≠ 模型逐 token 生成
        yield "token", {"text": chunk}
    yield "done", {"ok": True, "completed_steps": 1}


def collect(events) -> dict:
    """普通接口的消费方式：收齐同一条事件流拼装，不写第二套循环。"""
    text, ok = "", False
    for event_type, data in events:
        if event_type == "token":
            text += data["text"]
        if event_type == "done":
            ok = data["ok"]
    return {"ok": ok, "text": text}
```

### SSE 帧格式

编解码只有一处：`app/api/sse.py` 的 `format_sse()` / `parse_sse()`，格式 `event: <类型>\ndata: <单行 JSON>\n\n`。JSON 必须单行（`json.dumps`），手拼多行文本进 `data:` 会破帧。响应头关代理缓冲（`X-Accel-Buffering: no`、`Cache-Control: no-cache`），否则帧攒齐才下发。

```python
def format_sse(event: AgentEvent) -> str:
    payload = json.dumps(
        event.data,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return f"event: {event.type}\ndata: {payload}\n\n"
```

### 流中出错

流开始后状态码改不了：中途失败先发 `error` 帧（`code/message/request_id`，与 HTTP 错误信封同形），再发 `ok: false` 的 `done`，且 done 保留已完成步骤、模型调用与用量。只断连接不发 error，客户端分不清网络问题还是业务失败。

### 断开取消

`app/api/streaming.py` 的 `stream_with_disconnect()` 用 `asyncio.Queue` 解耦生产者（循环任务）与消费者（发送协程）；断开则取消生产者，取消传到模型调用与工具执行并落终态。只停消费者，后台还在调模型、落副作用。

```python
    producer = asyncio.create_task(produce())
    try:
        while True:
            if await request.is_disconnected():
                producer.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await producer
                log_event(
                    logger,
                    logging.INFO,
                    "agent.stream.disconnected",
                    request_id=request_id,
                )
                return

            try:
                event = await asyncio.wait_for(
                    queue.get(),
                    timeout=poll_interval,
                )
            except TimeoutError:
                continue
            if event is None:
                return
            yield format_sse(event)
    finally:
        if not producer.done():
            producer.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await producer
```

### request_id

`app/observability/context.py` 用 contextvar 绑定：中间件生成或校验客户端 `X-Request-ID`（`normalize_request_id()` 防超长/控制字符），循环、工具日志、错误信封、SSE 首帧共用同一号；任务落库后另有 task_id 关联（04、07 节）。

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例看完整帧文本，对照正常/fail 两条帧序：`python agent-lab/03-streaming-sse/main.py`。
2. `app/agent/models.py` + `loop.py`：定义 `AgentEvent`，让循环产出 status/tool_call/tool_result/token/done 事件序列；`run()` 改为收齐同一序列。
3. `app/api/sse.py`：实现 `format_sse()` / `parse_sse()` 唯一编解码点，往返无损。
4. `app/api/streaming.py`：实现 `stream_with_disconnect()`——队列解耦、断开检测、取消生产者、记日志；流中失败发 error+done。
5. 接 `POST /agent/stream`（关代理缓冲响应头）；中间件绑定 request_id 并贯穿日志与错误信封。
6. 手工验：`curl -N -X POST http://127.0.0.1:8000/agent/stream -H "content-type: application/json" -d '{"text":"multi 7*6 -> stream plan"}'` 看帧序，中途 Ctrl-C 后查服务日志的断开记录。

## 验收标准

- [ ] 示例断言全过；`parse_sse(format_sse(event))` 无损往返；
- [ ] curl 流式调用按序收到 status、tool_call、tool_result、token、done，不等全部跑完才出首帧；
- [ ] 同一输入 `POST /agent` 与 `/agent/stream` 结论一致（对照 steps 与最终文本）；
- [ ] 中途断开后日志有断开记录、生产者被取消、进程继续服务（再发一请求成功）；
- [ ] 构造流中超时：收到 error 帧 + `ok:false` 的 done，已完成步骤保留；HTTP 与流式错误都是 code/message/request_id 且同号；
- [ ] `.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- 断线重连：前端断开后能重连并续上未收到的内容（带事件 id）。
- 工具调用过程也流式展示：正在调哪个工具、参数、结果，实时可见。
- 背压处理：客户端读得慢时服务端不无限堆积，超时主动断开。

验收：中途刷新页面能续上；工具执行过程看得见；慢客户端不拖垮服务。

## 常见坑

- 流中出错只断连接不发 error；失败丢已完成步骤；流开始后还想改状态码。
- 普通与流式各写一套循环；把回答切块当逐 token 流对外承诺。
- 断开后继续跑；只停消费者不取消生产者。
- 忘关代理缓冲；`data:` 塞多行未转义文本；编解码多处手拼。
- request_id 中途换号；客户端 `X-Request-ID` 不校验直接用。
