# 04 SSE Streaming Chat UI

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). Companion: `react-lab/04-sse-chat-ui/` (`sse.ts` + `App.tsx`). Project anchors: `POST /agent/stream` in `app/main.py`, the frame format in `app/api/sse.py`, `EventType` in `app/agent/models.py`, and the event production order in `app/agent/loop.py`.

## Goals

- Read `POST /agent/stream` as a stream with `fetch`, parse SSE frame by frame, and render incrementally;
- Drive the UI by event type: status hints, tool progress, the answer appearing piece by piece, errors made visible;
- Support mid-stream cancellation (`AbortController`), and close out by calibrating against the structured result in the `done` event.

## Essential concepts

### Why EventSource will not work

The browser's native `EventSource` only sends GET and cannot carry a request body or custom headers. This project's streaming endpoint is `POST /agent/stream` with input `{text, conversation_id?}` (same as the synchronous version) and may need an `Authorization` header — so the only option is `fetch` + `response.body.getReader()` to read the stream manually. The upside is that cancellation and error handling work the same as for ordinary requests.

### Frame format and event table

The server's `format_sse()` (`app/api/sse.py`) emits each frame as two fixed lines plus a blank line: `event: <type>\ndata: <single-line JSON>\n\n`. There are six event types (`EventType` in `app/agent/models.py`), and the `data` shapes follow the producing code:

| Event | `data` shape | UI action |
|---|---|---|
| `status` | `{stage: "started", request_id, max_steps, max_tool_calls_per_turn}` | Show "Started / Thinking…" |
| `tool_call` | `{step, tool_call_id, tool, arguments}` | Insert a "running" tool card (refined in lesson 05) |
| `tool_result` | `{step: ToolExecutionStep}` (with `status`, `result`, `error_code`, `duration_ms`) | Update the matching card by `step.tool_call_id` |
| `token` | `{text}` | Append the chunk to the current assistant message |
| `error` | `{error: {code, message, request_id}}` | Show an error bar; always followed by a `done` with `ok: false` |
| `done` | `{ok, conversation_id, task_id, result?, status?, approval_id?, reason?, request_id?}` | Close out: calibrate the conversation id, end the loading state |

Three things to note. First, `token` events are the complete answer chunked and pushed piece by piece (`app/agent/loop.py` chunks `response.content`), not token-by-token model generation — do not let the UI copy mislead. Second, failures after the stream starts cannot change the HTTP status code, so they always go through an `error` event plus a `done` with `ok: false` (`reason` such as `model_error`, `conversation_busy`, `max_steps`); only failures before the stream starts (validation, conversation not found, auth/rate limiting) are HTTP error envelopes, and the wrapper must handle both. Third, `done.result` is an `AgentRunResult` (with `content`, `steps`, `stopped_reason`, `usage`); when approval is pending, `done` also carries `status: "approval_required"` and `approval_id`, but does **not** carry `pending_action` (that is a synchronous-version field) — pending-approval details require another call to `GET /approvals/{approval_id}` (lesson 05).

### Incremental parsing: partial and coalesced frames

Network chunking has nothing to do with SSE frame boundaries: one `read()` may yield half a frame or several frames. The correct approach is to keep a string buffer, decode with `TextDecoder` using `{stream: true}` (multi-byte Chinese characters may be split at a chunk boundary), split out complete frames on `\n\n`, keep the remainder in the buffer, and process any residue when the stream ends. Within each frame, read `event:` and `data:` line by line (`data:` may span multiple lines; per the SSE spec, join them with `\n` before `JSON.parse`).

### Cancellation means disconnecting

`AbortController.abort()` drops the connection; the backend's `app/api/streaming.py` detects the disconnect, cancels execution, and records the task as failed. So the "Stop" button does not merely stop a UI animation — it genuinely terminates the turn. The UI must mark what was received so far as "cancelled" and not pretend it succeeded.

## Hands-on task

Replace lesson 03's synchronous send with streaming, leaving the rest of the conversation logic unchanged:

1. Write `src/sse.ts`: `streamAgent(text, conversationId, {signal, onEvent})` — send the POST, check `res.ok` (throw `ApiError` from the error envelope on non-2xx), read the stream in a reader loop, split frames from the buffer, and invoke the callback with a typed event per frame.
2. UI state: on send, first append the user message and an empty assistant message (local temporary id); as `token` events arrive, append text to the end of that message; `status`/`tool_call` show a progress line; on `done`, calibrate the full text from `result.content`, calibrate the conversation from `conversation_id`, and clear the loading state.
3. Cancellation: show a "Stop" button while generating; clicking it calls `abort()`. After catching `AbortError`, mark the assistant message cancelled and restore input.
4. Errors: an `error` event shows `error.message` in the message area while keeping the partial text already received; send a message to a non-existent `conversation_id` and verify the pre-stream 404 takes the HTTP envelope branch.
5. Verify: in mock mode send `calc 12*8+5` and you should see, in order, status, tool call, tool result, the answer appearing piece by piece, and completion; send `delete record-1` and `done` should carry `approval_required` and an `approval_id` (show a notice for now; lesson 05 wires up confirmation).

## Code examples

Excerpted from the companion `sse.ts`: buffer frame-splitting is the core; the rest is plumbing.

```ts
export type AgentEvent =
  | { type: "status"; data: { stage: string; request_id: string } }
  | { type: "tool_call"; data: { step: number; tool_call_id: string; tool: string; arguments: Record<string, unknown> } }
  | { type: "tool_result"; data: { step: ToolStep } }
  | { type: "token"; data: { text: string } }
  | { type: "error"; data: { error: { code: string; message: string; request_id: string } } }
  | { type: "done"; data: DoneData };

export async function streamAgent(
  text: string,
  conversationId: string | undefined,
  opts: { signal?: AbortSignal; onEvent: (e: AgentEvent) => void },
): Promise<void> {
  const res = await fetch("/api/agent/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
    signal: opts.signal,
  });
  if (!res.ok || !res.body) {
    // Failure before the stream starts: HTTP error envelope (same shape as lesson 03)
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? `Request failed (HTTP ${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const event = parseFrame(frame);
      if (event) opts.onEvent(event);
    }
  }
}

function parseFrame(frame: string): AgentEvent | null {
  let type = "message";
  const dataLines: string[] = [];
  for (const line of frame.split("\n")) {
    if (line.startsWith("event:")) type = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (!dataLines.length) return null;
  return { type, data: JSON.parse(dataLines.join("\n")) } as AgentEvent;
}
```

## Official docs

- React (Chinese): [Referencing Values with Refs](https://zh-hans.react.dev/learn/referencing-values-with-refs), [useRef reference](https://zh-hans.react.dev/reference/react/useRef)
- MDN: [Server-Sent Events](https://developer.mozilla.org/zh-CN/docs/Web/API/Server-sent_events), [ReadableStream](https://developer.mozilla.org/zh-CN/docs/Web/API/ReadableStream), [TextDecoder](https://developer.mozilla.org/zh-CN/docs/Web/API/TextDecoder)
- Vite: [server.proxy config](https://vite.dev/config/server-options) (the proxy passes streaming responses through by default)

## Acceptance criteria

- [ ] After sending, the answer appears piece by piece (not all at once after completion), and tool turns show progress events;
- [ ] Frame parsing withstands partial/coalesced frames: feeding the parser chopped-up frame text gives the same result as whole frames;
- [ ] After clicking "Stop", the UI accepts input again, the partial text is kept and marked cancelled, and the backend task does not report success;
- [ ] Pre-stream errors (bad conversation id) and mid-stream errors (`error` event) both produce clear messages, and the loading state always clears after `done`.

## Common pitfalls

- **Forcing EventSource onto a POST endpoint**: it cannot send a request body; this project must read the stream with fetch.
- **Assuming one read equals one frame**: chunk boundaries are arbitrary, so buffer-based frame splitting is mandatory; forgetting `{stream: true}` on `TextDecoder` garbles split Chinese characters.
- **Handling only token, not done/error**: the loading state never clears and errors are swallowed; `done` is the only close-out signal.
- **Proxy/gateway buffering**: if a reverse proxy holds the response until it is complete before sending it down, streaming loses its point (disable buffering in lesson 06); the local Vite proxy passes through by default.
- **Treating cancellation as success**: text received before abort is only a partial result; mark it cancelled and never write it into a "completed" state.
