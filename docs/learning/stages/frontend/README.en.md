# Stage 4 Frontend Development: Learning Plan

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). The prerequisite is [Stage 3 Agent Development](../agent/README.en.md): the backend already runs — `app/main.py` provides the conversation, Agent, streaming, and approval endpoints, and `app/api/sse.py` defines the SSE frame format. This stage does not change the backend; it only builds a browser frontend for it: React + TypeScript + Vite, from scaffolding the project and splitting components to calling the API, all the way to streaming chat, tool-call display, and deployment.

The companion code lives in `react-lab/` at the repository root, one directory per lesson with entry point `App.tsx` (some lessons also have `api.ts` / `sse.ts`), numbered to match this document; each lesson directory's `README.md` explains how to run it with Vite. The examples connect to the local backend at `http://127.0.0.1:8000` by default (`.venv/bin/python -m uvicorn app:app --reload`, see the root `README.md`); with no real model quota, mock mode is enough: `calc 12*8+5` triggers the `calculator` tool, and `delete record-1` triggers the approval-requiring `delete_record` (see `app/models/mock.py`).

## Order and how to study

Work through them in order: first get the environment and dev server running (01), then learn components and state (02), then connect to the real API (03), replace the synchronous call with SSE streaming (04), build the display for tool calls and approvals (05), and finally build and deploy (06). Each lesson follows the same four steps: run the example → read the explanation and compare it against the project API → do the hands-on task → self-test against the acceptance criteria (only check it off in the workbench when you can demonstrate it and point to evidence).

| Lesson | Topic | Companion code | Project anchor |
|---|---|---|---|
| [01 Environment and Vite](01-environment-vite.en.md) | Node, scaffolding, dev server, proxy, and environment variables | `react-lab/01-environment-vite/` | `GET /health` in `app/main.py`, `app/core/cors.py` |
| [02 Components and state](02-components-state.en.md) | Component splitting, props, useState, lists, and controlled inputs | `react-lab/02-components-state/` | The data shapes of conversations/messages (`app/persistence/models.py`) |
| [03 Calling the FastAPI API](03-api-client.en.md) | fetch wrapper, types, error envelope, conversation CRUD | `react-lab/03-api-client/` | Conversation and `POST /agent` routes in `app/main.py` |
| [04 SSE streaming chat UI](04-sse-chat-ui.en.md) | Streaming fetch reads, frame parsing, incremental rendering, cancellation | `react-lab/04-sse-chat-ui/` | `POST /agent/stream`, `app/api/sse.py`, `app/agent/models.py` |
| [05 Tool-call display](05-tool-call-ui.en.md) | tool_call/tool_result cards, approval confirmation | `react-lab/05-tool-call-ui/` | Events in `app/agent/loop.py`, `POST /approvals/{id}/approve\|reject` |
| [06 Deployment](06-deploy.en.md) | build, static hosting, same-origin and CORS, Token boundaries | `react-lab/06-deploy/` | `Dockerfile`, `compose.yaml`, `app/core/config.py` |

## API quick reference (the project code is authoritative)

The frontend uses only the real endpoints below, with shapes expanded lesson by lesson; when unsure, open the backend's `http://127.0.0.1:8000/docs` and check the OpenAPI spec — do not invent fields from memory.

| Method and path | Purpose | Key shape |
|---|---|---|
| `GET /health` | Liveness probe (no Token needed) | `{status, mode, orchestrator, tools}` |
| `POST /conversations` | Create a conversation (201) | In `{title?}`, out `{id, title, created_at, updated_at}` |
| `GET /conversations?limit&offset&q` | Conversation list | Returns an array directly (not a pagination envelope) |
| `GET /conversations/{id}` | Conversation + history | `{conversation, messages, messages_total, messages_truncated, tasks, tasks_total, tasks_truncated}` |
| `PATCH /conversations/{id}` | Rename | In `{title}`, out the conversation record |
| `DELETE /conversations/{id}` | Delete a conversation | `{deleted, conversation_id, deleted_counts}` |
| `POST /agent` | Run one turn synchronously | In `{text, conversation_id?}`, out includes `result`, `steps`, `conversation_id`, `task_id`, plus `approval_id` and `pending_action` when approval is pending |
| `POST /agent/stream` | Run one turn over SSE | Events `status` / `tool_call` / `tool_result` / `token` / `error` / `done` |
| `GET /approvals/{id}` | Approval details | `{id, task_id, conversation_id, tool_call_id, tool_name, arguments, status, ...}` |
| `POST /approvals/{id}/approve`, `POST /approvals/{id}/reject` | Approve/reject a tool | Out `{approval, task}` |
| `GET /tools` | Tool list | `{tools, tools_total}`, each item includes `requires_approval` and `side_effect` |

Unified error envelope: HTTP error bodies are `{"error": {"code", "message", "request_id"}}` (validation errors also have `error.details`); failures after a streaming endpoint has started go through the SSE `error` event, whose `data` is likewise `{"error": {...}}`, followed by a `done` with `ok: false`.

## One principle running through the whole stage

The backend is the source of truth and the frontend is only its projection: fields follow what the API returns and are never invented; the streaming process renders incrementally from events and finally closes out with the structured result in `done`; dangerous actions (tools that require approval) must wait for the user's explicit confirmation in the UI and are never auto-approved. Every design in the six lessons is this principle applied at a different layer.
