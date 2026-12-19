# Week 4: Streaming responses and error handling

Period: 2026-12-19. Budget: 3–4 hours.
Goal: stream Agent execution over SSE, keep request correlation, cancel disconnected
work, and return one predictable error format everywhere.

**Status: Complete.** All five tasks and six acceptance checks passed on 2026-12-19.

## Tasks

- [x] W04-T01（[Issue #87](https://github.com/code-chenxi/agent-starter/issues/87) /
  [PR #92](https://github.com/code-chenxi/agent-starter/pull/92)）Add request IDs,
  pure ASGI middleware, and correlated structured request logs.
- [x] W04-T02（[Issue #88](https://github.com/code-chenxi/agent-starter/issues/88) /
  [PR #93](https://github.com/code-chenxi/agent-starter/pull/93)）Add typed streaming
  events and derive normal runs from the same event path.
- [x] W04-T03（[Issue #89](https://github.com/code-chenxi/agent-starter/issues/89) /
  [PR #94](https://github.com/code-chenxi/agent-starter/pull/94)）Serve
  `POST /agent/stream` with SSE framing and disconnect cancellation.
- [x] W04-T04（[Issue #90](https://github.com/code-chenxi/agent-starter/issues/90) /
  [PR #95](https://github.com/code-chenxi/agent-starter/pull/95)）Standardize HTTP
  and streaming errors.
- [x] W04-T05（[Issue #91](https://github.com/code-chenxi/agent-starter/issues/91) /
  [PR #96](https://github.com/code-chenxi/agent-starter/pull/96)）Add end-to-end
  tests, documentation, and runnable examples.

## Acceptance

- [x] The client receives ordered `status`, `tool_call`, `tool_result`, `token`,
  and `done` SSE frames.
- [x] SSE frame names and JSON data are stable and machine-readable.
- [x] `POST /agent` remains available and shares the same loop logic.
- [x] Disconnecting a stream cancels the producer instead of completing unused work.
- [x] HTTP and stream failures use `code`, `message`, and `request_id`.
- [x] Request middleware, Agent Loop, error logs, and tool logs share one request ID.

## Event Format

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

On failure, an `error` event carries:

```json
{
  "error": {
    "code": "MODEL_TIMEOUT",
    "message": "模型请求超时，请稍后重试",
    "request_id": "..."
  }
}
```

It is followed by `done` with `ok: false`. For domain failures such as a failed
tool step or the configured step limit, and for model failures after earlier
steps completed, `done` retains the structured `result` so clients and
persisted traces keep completed steps, model calls, and token usage.
Non-streaming errors use the same three fields inside the top-level `error`
object.

## Run and Verify

```bash
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -H "X-Request-ID: demo-stream-1" \
  -d '{"text":"multi 23*4 -> stream plan"}'
```

Stop `curl` during the stream to exercise the disconnect path. The producer task
is cancelled and logged as `agent.stream.disconnected`.

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19: **80 passed**, fully offline. The suite covers normal
responses, SSE frame order, timeout events, tool failures, disconnect cancellation,
validation errors, 404 responses, unexpected 500 containment, and request-log
correlation.
