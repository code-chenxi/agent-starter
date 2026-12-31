# 03 Calling the FastAPI API

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). Companion: `react-lab/03-api-client/` (`api.ts` + `App.tsx`). Project anchors: the conversation and `POST /agent` routes in `app/main.py`, the error envelope in `app/core/errors.py`, and the Bearer token check in `app/core/auth.py`.

## Goals

- Replace lesson 02's fake data with the real API: list/create/rename/delete conversations, open a conversation to see its history, and send one turn synchronously via `POST /agent`;
- Funnel all requests into a single `api.ts`: base address, JSON, error envelope, and (optional) Token written in exactly one place;
- Align API shapes with TypeScript types matching the backend, and branch errors on `error.code` rather than guessing from status codes.

## Essential concepts

### Check the real shapes first, then write the types

The endpoints used in this lesson (per `app/main.py`; check `http://127.0.0.1:8000/docs`):

| Endpoint | In | Out |
|---|---|---|
| `GET /conversations?limit=50&offset=0&q=` | Query parameters (`limit` 1–200) | A plain `Conversation[]` array, no pagination envelope |
| `POST /conversations` (201) | `{title?}` (≤200 characters) | `Conversation` |
| `GET /conversations/{id}` | — | `{conversation, messages, messages_total, messages_truncated, tasks, tasks_total, tasks_truncated}` |
| `PATCH /conversations/{id}` | `{title}` (required, non-empty) | `Conversation` |
| `DELETE /conversations/{id}` | — | `{deleted, conversation_id, deleted_counts}` |
| `POST /agent` | `{text, conversation_id?}` (`text` 1–500 characters) | `{request_id, status, stopped_reason, tool, args, result, steps, model_calls, usage, conversation_id, task_id, approval_id?, pending_action?}` |

In `POST /agent`, `result` is the answer text and `steps` is the array of tool execution records (each step has `step`, `tool_call_id`, `tool`, `arguments`, `status`, `result`, `error_code`, `duration_ms`; see `ToolExecutionStep` in `app/agent/models.py`); omitting `conversation_id` creates a new conversation and returns its id in the response. When approval is pending, `status` is `approval_required`, with `approval_id` and `pending_action: {tool, arguments}` also present — handled in lesson 05.

### The unified error envelope

HTTP error bodies are always `{"error": {"code", "message", "request_id"}}` (`app/core/errors.py`), with 422 validation errors additionally carrying `error.details`. The frontend wrapper turns any non-2xx into an `ApiError` carrying the `code`, and the UI branches on the code: `CONVERSATION_NOT_FOUND` (404, the conversation was deleted) refreshes the list, `CONVERSATION_BUSY` (409, the conversation has an unfinished task / pending approval) prompts the user to deal with that first, `UNAUTHORIZED` (401) points at a Token problem, and `VALIDATION_ERROR` (422) shows `details` next to the form. `fetch` itself only rejects on network-layer failure; HTTP 4xx/5xx do not throw — you must check `res.ok` yourself. This is the most common missed check.

### Send the Token only when needed, and never commit it

The backend does no auth by default; once `AGENT_API_TOKEN` is set, everything except `/health` requires `Authorization: Bearer <token>`. The frontend wrapper reserves `setApiToken()` to inject the header, and the Token may only come from runtime user input (e.g. stored in `sessionStorage`) — never hardcoded or baked into a `VITE_` variable for release (the iron rule from lesson 01). Local development sets no Token by default; leave this path as an interface for now, unused.

### Loading, races, and the limits of optimistic updates

Every request has three states — loading, success, failure — and the UI must render each. When switching conversations quickly, an old request may return late and overwrite newer data; use an incrementing sequence number or `AbortController` to discard stale responses. Create/rename/delete can update the UI first and await confirmation (optimistic update), but failures must roll back with a message; for operations with side effects and uncertain outcomes like sending a message, do not optimistically fake an assistant reply — honestly wait for the response (lesson 04 improves the feel with streaming).

## Hands-on task

On the Vite project from lesson 01 (with the `/api` proxy configured), wire lesson 02's skeleton to the real API:

1. Write `src/api.ts`: a `request<T>()` wrapper (base address defaults to `/api`, overridable via `VITE_API_BASE`), `ApiError`, and the six functions `listConversations` / `createConversation` / `getConversation` / `renameConversation` / `deleteConversation` / `runAgent` with their types.
2. Conversation list: fetch `GET /conversations` on page load; "New" calls `POST /conversations`, inserts the returned record at the head of the list, and selects it; rename and delete go through `PATCH`/`DELETE`, with a confirmation before deleting.
3. History: when a conversation is selected, fetch `GET /conversations/{id}` and render `messages` (showing only `user`/`assistant`); note the response is an envelope object with messages in the `messages` field — do not treat the whole response as an array.
4. Synchronous send: call `POST /agent`, disabling input and showing "Thinking…" meanwhile; on success, append the user message and `result` to the message list and calibrate the current conversation from the response `conversation_id` (the new-conversation case); on failure, show the backend `message` based on `error.code`.
5. Verify a tool turn: in mock mode send `calc 12*8+5` and confirm `steps` contains a `completed` `calculator` record and the answer includes the result; send `delete record-1` and confirm the response `status` is `approval_required` with an `approval_id` (just show a notice for now; lesson 05 builds the confirm button).

## Code examples

Excerpted from the companion `api.ts`: one wrapper absorbs what all endpoints have in common.

```ts
const BASE = import.meta.env.VITE_API_BASE ?? "/api";

export class ApiError extends Error {
  status: number;
  code: string;
  requestId?: string;

  constructor(status: number, code: string, message: string, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

let apiToken: string | null = null;
export function setApiToken(token: string | null) {
  apiToken = token;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(apiToken ? { Authorization: `Bearer ${apiToken}` } : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as
      | { error?: { code?: string; message?: string; request_id?: string } }
      | null;
    throw new ApiError(
      res.status,
      body?.error?.code ?? "HTTP_ERROR",
      body?.error?.message ?? `Request failed (HTTP ${res.status})`,
      body?.error?.request_id,
    );
  }
  return (await res.json()) as T;
}

export interface AgentResponse {
  request_id: string;
  status: string;
  stopped_reason: string;
  result: string;
  steps: ToolStep[];
  conversation_id: string;
  task_id: string;
  approval_id?: string;
  pending_action?: { tool: string; arguments: Record<string, unknown> };
}

export const runAgent = (text: string, conversationId?: string) =>
  request<AgentResponse>("/agent", {
    method: "POST",
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
  });
```

## Official docs

- React (Chinese): [Synchronizing with Effects](https://zh-hans.react.dev/learn/synchronizing-with-effects), [You Might Not Need an Effect](https://zh-hans.react.dev/learn/you-might-not-need-an-effect)
- MDN: [Using the Fetch API](https://developer.mozilla.org/zh-CN/docs/Web/API/Fetch_API/Using_Fetch), [AbortController](https://developer.mozilla.org/zh-CN/docs/Web/API/AbortController)
- TypeScript: [Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html)

## Acceptance criteria

- [ ] Conversation CRUD and history loading all go through the real API, and the data survives a page refresh (persisted by the backend);
- [ ] All requests go through the single `api.ts` wrapper, with no scattered `fetch` calls or hardcoded addresses in components;
- [ ] With the backend stopped or a wrong conversation id, the UI shows the backend `error.message` (or a clear network-failure message) — no blank page, no swallowed errors;
- [ ] `calc 12*8+5` shows the tool step record; rapid conversation switching does not mix up data.

## Common pitfalls

- **Assuming fetch throws on 404**: it does not; check `res.ok` and parse the error envelope.
- **Confusing the list and detail responses**: `GET /conversations` is a plain array; `GET /conversations/{id}` is an envelope containing `messages`.
- **Passing an empty string for `conversation_id`**: the backend validates non-empty; omit the field or pass `null` to create a new conversation.
- **Races overwriting data**: click two conversations in a row and the slow old response arrives last, covering the new list — discard stale results with a sequence number / Abort.
- **Hardcoding the Token in the frontend**: bundling makes it public; runtime input only, and auth stays off locally by default.
