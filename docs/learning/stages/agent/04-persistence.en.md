# 04 Conversation Persistence and Task Management

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/04-persistence/main.py`. Project landing spots: `app/persistence/`, `app/agent/execution.py`. For general database principles, see Stage 2, Section 02.

## Goals

- Conversations, messages, and tasks are persisted to SQLite and survive restarts;
- Routes don't write SQL; access goes through the repository;
- The task state machine is explicit, and terminal states are immutable;
- Storage failures map to 503, without leaking underlying exceptions.

## Necessary Concepts

### Three Tables and Foreign Keys

`conversations(id, title, timestamps)`, `messages(id, conversation_id→conversations, role, content, …)`, `agent_tasks(id, conversation_id→conversations, status, steps, usage, timestamps, …)`, with record models in `app/persistence/models.py`. Foreign keys ensure messages/tasks cannot hang off a nonexistent conversation, and every connection enables `PRAGMA foreign_keys=ON`; messages are returned in insertion order (auto-increment id), not sorted by timestamp.

```python
SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, title TEXT);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL
        REFERENCES conversations(id),
    role TEXT NOT NULL, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agent_tasks (
    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL
        REFERENCES conversations(id),
    status TEXT NOT NULL, result TEXT);
"""
```

### The Repository Layer

`SQLiteRepository` methods are in business language: `create_conversation`, `add_message`, `list_messages`, `prepare_execution`, `create_task`, `mark_task_running`, `complete_task_with_message`, `fail_task`, `get_task`. Regular and streaming share the same persistence path (`AgentExecutionStore` in `app/agent/execution.py`, including serialization of rounds within the same conversation). Multi-step writes are in the same transaction: completing a task + writing the assistant message land atomically; the user message is persisted before running, and the assistant message after success.

### Task State Machine and Immutable Terminal States

`pending → running → completed | failed`; a high-risk pause enters `awaiting_approval` (Section 02), and a disconnect lands in `CLIENT_DISCONNECTED` (Section 07). Immutable terminal states rely on atomic conditional updates: only non-terminal states can transition, and a late cancellation/callback cannot change an already-completed result. On restart, leftover non-terminal tasks are wrapped up into explicit terminal states by `reconcile_interrupted_work()`, rather than staying in running forever.

```python
    def transition(self, task_id: str, new_status: str,
                   result: str | None = None) -> bool:
        """原子条件更新：只有非终态能转换，第一个终态生效。

        返回 False 表示任务已是终态（迟到的取消/回调不覆盖结果）。
        """
        with self._conn:
            cur = self._conn.execute(
                "UPDATE agent_tasks SET status = ?, result = ?"
                " WHERE id = ? AND status IN ('pending', 'running')",
                (new_status, result, task_id))
        return cur.rowcount == 1
```

### Error Mapping and Backup

Not found returns `None` → 404; storage that cannot be opened / fails to write throws `PersistenceError` → HTTP 503 + `PERSISTENCE_ERROR`, with details going only into logs carrying the request_id. Backups go through `app/persistence/backup.py` (in WAL mode, copying only the `.db` loses the latest writes in `-wal`); retention cleanup only touches terminal-state history and is off by default.

```python
repo.close()
# 模拟重启：同一文件重连，会话/消息/任务都在
reopened = Repository(path)
assert reopened.history("c1") == [
    ("user", "你好"), ("assistant", "你好，有什么可以帮你")]
assert reopened.get_task("t1") == ("completed", "101")
reopened.close()
```

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example, comparing the three groups of assertions — three-table foreign keys, immutable terminal states, and retention across reconnection: `python agent-lab/04-persistence/main.py`.
2. `app/persistence/models.py` + `repository.py`: build the three-table schema and record models; implement the repository methods for conversations/messages/tasks, with parameterized queries, results materialized inside the lock (no live cursors returned), and connections enabling foreign keys and WAL.
3. Task state machine: `create_task` → `mark_task_running` → `complete_task_with_message` / `fail_task`, with all transitions using atomic conditional updates; startup reconciliation wraps up leftover non-terminal tasks.
4. `app/agent/execution.py`: regular and streaming runs share the prepare → run → wrap-up orchestration, with rounds in the same conversation serialized to prevent history interleaving.
5. APIs: `POST/GET /conversations`, `GET /conversations/{id}`, `POST /agent` and `/agent/stream` with `conversation_id`, `GET /tasks/{id}` (status, steps, usage, timestamps).
6. Error mapping: nonexistent → 404, storage failure → 503 + `PERSISTENCE_ERROR`; tests inject `:memory:` / temporary files and do not pollute the real database.

## Acceptance Criteria

- [ ] All assertions in the example pass;
- [ ] After creating a conversation, it appears in the `GET /conversations` list; sending two rounds in a row with a conversation_id, the messages alternate user/assistant in the correct order;
- [ ] `GET /tasks/{id}` has complete status, steps, usage, and timestamps;
- [ ] Stop the service and restart with the same database file (`AGENT_DATABASE_PATH`); conversations/messages/completed tasks are all still there;
- [ ] Sending a cancellation/failure transition to an already-completed task does not change the result (immutable terminal states);
- [ ] Point the database path at an unwritable location and send a request: you get 503 + `PERSISTENCE_ERROR`, with the request_id in the log and no stack trace leaking;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Conversation search and export: search historical conversations by keyword and export as Markdown.
- Context compression: long conversations automatically summarize old messages, preserving key facts, with controllable token usage.
- Multi-client consistency: the same conversation open in two clients, with messages neither lost nor duplicated.

Acceptance: you can search and export; after chatting for 50 rounds it still remembers the key information from the beginning without exceeding the context.

## Common Pitfalls

- Writing SQL directly in routes; SQL injection by concatenation; returning live cursors.
- Terminal states being overwritable; not landing in a terminal state after cancellation, leaving tasks running forever.
- Declaring foreign keys without enabling the connection switch; sorting messages by timestamp; backing up by copying only the `.db` and losing the WAL.
- Multi-step writes committing step by step, leaving half-finished work; tests polluting the real database.
- Treating not-found as a failure and a failure as not-found; returning underlying exceptions verbatim.
