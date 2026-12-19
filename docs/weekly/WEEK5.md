# Week 5: SQLite persistence

Period: 2026-12-19. Budget: 3–4 hours.
Goal: preserve conversations, messages, and task execution state across process
restarts without leaking database details.

**Status: Complete.** All five tasks and six acceptance checks passed on 2026-12-19.

## Tasks

- [x] W05-T01（[Issue #97](https://github.com/code-chenxi/agent-starter/issues/97) /
  [PR #102](https://github.com/code-chenxi/agent-starter/pull/102)）Add the SQLite
  schema, typed records, and repository layer.
- [x] W05-T02（[Issue #98](https://github.com/code-chenxi/agent-starter/issues/98) /
  [PR #103](https://github.com/code-chenxi/agent-starter/pull/103)）Expose
  conversation create, list, and detail APIs.
- [x] W05-T03（[Issue #99](https://github.com/code-chenxi/agent-starter/issues/99) /
  [PR #104](https://github.com/code-chenxi/agent-starter/pull/104)）Persist
  messages and task lifecycle for regular and streaming Agent runs.
- [x] W05-T04（[Issue #100](https://github.com/code-chenxi/agent-starter/issues/100) /
  [PR #105](https://github.com/code-chenxi/agent-starter/pull/105)）Verify task
  queries, missing records, restart durability, and storage failures.
- [x] W05-T05（[Issue #101](https://github.com/code-chenxi/agent-starter/issues/101) /
  [PR #106](https://github.com/code-chenxi/agent-starter/pull/106)）Document schema,
  endpoints, persistence behavior, and verification.

## Acceptance

- [x] `POST /conversations`, `GET /conversations`, and
  `GET /conversations/{id}` work.
- [x] User and successful assistant messages are stored in order.
- [x] Agent tasks move through `pending`, `running`, `completed`, or `failed`, and
  `GET /tasks/{id}` exposes state, steps, usage, and timestamps.
- [x] Recreating the app with the same SQLite file preserves all records.
- [x] Storage failures map to HTTP 503 with `PERSISTENCE_ERROR` and correlated logs.
- [x] Repository and API tests cover success, failure, missing records, cancellation,
  rollback-safe foreign keys, and reconnect persistence.

## Data Design

SQLite is accessed through `app/persistence/repository.py`, not directly from route
functions. Tables use foreign keys and WAL mode:

- `conversations`: ID, title, creation/update timestamps.
- `messages`: conversation ID, role, content, creation timestamp.
- `agent_tasks`: conversation ID, request ID, status, input/output, error details,
  serialized steps/usage, model-call count, and lifecycle timestamps.

The default file is `data/agent.db` and can be changed with
`AGENT_DATABASE_PATH`. Tests inject `:memory:` or a pytest temporary file.

Post-plan hardening makes `completed` and `failed` task states immutable.
Completion and failure now use atomic conditional updates, so only the first
terminal transition wins even when late cancellation or duplicate handlers run
concurrently. Repository reads materialize rows while holding the lock instead
of returning live SQLite cursors.

Approval creation is also an atomic task transition: only `pending` or
`running` tasks can enter `awaiting_approval`, so a terminal task cannot
acquire a new pending approval or be revived by a late handler.

## API Example

```bash
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'
# copy conversation_id and task_id from the response

curl -s http://127.0.0.1:8000/conversations
curl -s http://127.0.0.1:8000/conversations/<conversation_id>
curl -s http://127.0.0.1:8000/tasks/<task_id>
```

Restart the server and repeat the two `GET` requests: data remains available.
Supplying `conversation_id` in a later `/agent` or `/agent/stream` request appends
messages and tasks to that conversation.

## Run and Verify

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19: **97 passed**, offline. Run 5 exits with a temporary
database, closes the app, creates a new app against the same file, and verifies
the conversation, messages, and completed task.
