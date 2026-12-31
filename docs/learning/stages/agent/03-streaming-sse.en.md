# 03 Streaming Responses with SSE

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/03-streaming-sse/main.py`. Project landing spots: `app/api/sse.py`, `app/api/streaming.py`, `app/agent/models.py`, `app/observability/context.py`.

## Goals

- The Agent execution process is pushed frame by frame over SSE, without waiting for everything to finish;
- The regular and streaming APIs share the same loop logic;
- A client disconnect immediately cancels the background work;
- The same request_id throughout, with a unified error format.

## Necessary Concepts

### Typed Events: One Path, Two Exits

SSE (Server-Sent Events) is one-way push: the HTTP response does not end, and the server keeps writing frame by frame. The key design is that events are the single source of truth: `AgentLoop.stream()` produces an `AgentEvent` sequence, the streaming API sends it frame by frame, and `AgentLoop.run()` collects the same sequence to assemble an `AgentRunResult` — two sets of loops will drift apart sooner or later. The frame order is fixed: `status` → `tool_call` → `tool_result` (possibly multiple rounds) → `token` → `done` (carrying the structured result). The tokens are chunks of the complete answer, not the model generating token by token; don't confuse the two externally.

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

### SSE Frame Format

Encoding/decoding lives in only one place: `format_sse()` / `parse_sse()` in `app/api/sse.py`, in the format `event: <type>\ndata: <single-line JSON>\n\n`. The JSON must be single-line (`json.dumps`); hand-assembling multi-line text into `data:` breaks the frame. Response headers disable proxy buffering (`X-Accel-Buffering: no`, `Cache-Control: no-cache`), otherwise frames are only delivered once they've accumulated.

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

### Errors Mid-Stream

After the stream starts, the status code cannot be changed: a midway failure first sends an `error` frame (`code/message/request_id`, the same shape as the HTTP error envelope), then a `done` with `ok: false`, and done preserves the completed steps, model calls, and usage. Just dropping the connection without sending an error leaves the client unable to distinguish a network problem from a business failure.

### Disconnect Cancellation

`stream_with_disconnect()` in `app/api/streaming.py` uses an `asyncio.Queue` to decouple the producer (the loop task) from the consumer (the sending coroutine); on disconnect, the producer is cancelled, and the cancellation propagates to the model call and tool execution and lands in a terminal state. If you only stop the consumer, the background is still calling the model and producing side effects.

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

`app/observability/context.py` binds it with a contextvar: the middleware generates it or validates the client's `X-Request-ID` (`normalize_request_id()` guards against overlong values / control characters), and the loop, tool logs, error envelope, and the first SSE frame all share the same number; after a task is persisted, there is also a task_id association (Sections 04 and 07).

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example to see the complete frame text, comparing the normal/fail frame sequences: `python agent-lab/03-streaming-sse/main.py`.
2. `app/agent/models.py` + `loop.py`: define `AgentEvent` and have the loop produce the status/tool_call/tool_result/token/done event sequence; change `run()` to collect the same sequence.
3. `app/api/sse.py`: implement `format_sse()` / `parse_sse()` as the single encoding/decoding point, with lossless round-trips.
4. `app/api/streaming.py`: implement `stream_with_disconnect()` — queue decoupling, disconnect detection, producer cancellation, logging; mid-stream failures send error+done.
5. Wire up `POST /agent/stream` (with proxy-buffering-disabling response headers); the middleware binds request_id and threads it through logs and the error envelope.
6. Verify manually: `curl -N -X POST http://127.0.0.1:8000/agent/stream -H "content-type: application/json" -d '{"text":"multi 7*6 -> stream plan"}'` to watch the frame order; after Ctrl-C midway, check the service log for the disconnect record.

## Acceptance Criteria

- [ ] All assertions in the example pass; `parse_sse(format_sse(event))` round-trips losslessly;
- [ ] A curl streaming call receives status, tool_call, tool_result, token, done in order, without waiting for everything to finish before the first frame appears;
- [ ] For the same input, `POST /agent` and `/agent/stream` reach consistent conclusions (compare steps and the final text);
- [ ] After a midway disconnect, the log has a disconnect record, the producer is cancelled, and the process keeps serving (another request succeeds);
- [ ] Construct a mid-stream timeout: you receive an error frame + a done with `ok:false`, with completed steps preserved; HTTP and streaming errors are both code/message/request_id with the same number;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Reconnection after disconnect: after the frontend disconnects, it can reconnect and resume the content it hasn't received (with event ids).
- Also stream the tool calling process: which tool is being called, its arguments, and its result, visible in real time.
- Backpressure handling: when the client reads slowly, the server does not pile up without limit, and proactively disconnects on timeout.

Acceptance: refreshing the page midway resumes; the tool execution process is visible; a slow client does not drag down the service.

## Common Pitfalls

- On a mid-stream error, only dropping the connection without sending an error; losing completed steps on failure; still trying to change the status code after the stream has started.
- Writing separate loops for regular and streaming; promising answer-chunking externally as token-by-token streaming.
- Continuing to run after disconnect; only stopping the consumer without cancelling the producer.
- Forgetting to disable proxy buffering; stuffing multi-line unescaped text into `data:`; hand-assembling encoding/decoding in multiple places.
- The request_id changing midway; using the client's `X-Request-ID` directly without validation.
