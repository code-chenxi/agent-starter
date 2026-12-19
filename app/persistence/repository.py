"""Thread-safe SQLite repository using only the Python standard library."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.persistence.models import (
    AgentTaskRecord,
    ConversationRecord,
    StoredMessage,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('system', 'user', 'assistant', 'tool')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, created_at);

CREATE TABLE IF NOT EXISTS agent_tasks (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    request_id TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    input_text TEXT NOT NULL,
    output_text TEXT,
    error_code TEXT,
    error_message TEXT,
    steps_json TEXT NOT NULL DEFAULT '[]',
    usage_json TEXT NOT NULL DEFAULT '{}',
    model_calls INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    started_at TEXT,
    finished_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_conversation
    ON agent_tasks(conversation_id, created_at);
"""


class PersistenceError(Exception):
    """Stable application error for storage failures."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_text(value: datetime) -> str:
    return value.isoformat()


class SQLiteRepository:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(database_path)
        self._connection: sqlite3.Connection | None = None
        self._lock = threading.RLock()

    def _connect(self) -> sqlite3.Connection:
        if self._connection is not None:
            return self._connection
        try:
            if self.database_path == ":memory:":
                connection = sqlite3.connect(
                    ":memory:",
                    check_same_thread=False,
                    timeout=5,
                )
            else:
                path = Path(self.database_path).expanduser()
                path.parent.mkdir(parents=True, exist_ok=True)
                connection = sqlite3.connect(
                    path,
                    check_same_thread=False,
                    timeout=5,
                )
                connection.execute("PRAGMA journal_mode=WAL")
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")
            connection.executescript(SCHEMA)
            connection.commit()
        except (OSError, sqlite3.Error) as exc:
            raise PersistenceError("database initialization failed") from exc
        self._connection = connection
        return connection

    def close(self) -> None:
        with self._lock:
            if self._connection is not None:
                self._connection.close()
                self._connection = None

    def _execute(
        self,
        statement: str,
        parameters: tuple[Any, ...] = (),
    ) -> sqlite3.Cursor:
        with self._lock:
            connection = self._connect()
            try:
                with connection:
                    return connection.execute(statement, parameters)
            except sqlite3.Error as exc:
                raise PersistenceError("database operation failed") from exc

    def create_conversation(self, title: str | None = None) -> ConversationRecord:
        now = _as_text(_utcnow())
        conversation_id = uuid4().hex
        normalized_title = (title or "").strip() or "新会话"
        self._execute(
            """
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (conversation_id, normalized_title[:200], now, now),
        )
        conversation = self.get_conversation(conversation_id)
        assert conversation is not None
        return conversation

    def get_conversation(self, conversation_id: str) -> ConversationRecord | None:
        cursor = self._execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        )
        row = cursor.fetchone()
        return self._conversation_from_row(row) if row else None

    def list_conversations(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ConversationRecord]:
        safe_limit = min(max(limit, 1), 200)
        safe_offset = max(offset, 0)
        cursor = self._execute(
            """
            SELECT * FROM conversations
            ORDER BY updated_at DESC, id DESC
            LIMIT ? OFFSET ?
            """,
            (safe_limit, safe_offset),
        )
        return [self._conversation_from_row(row) for row in cursor.fetchall()]

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
    ) -> StoredMessage:
        now = _as_text(_utcnow())
        message_id = uuid4().hex
        self._execute(
            """
            INSERT INTO messages (id, conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (message_id, conversation_id, role, content, now),
        )
        self._execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        message = self.get_message(message_id)
        assert message is not None
        return message

    def get_message(self, message_id: str) -> StoredMessage | None:
        cursor = self._execute(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,),
        )
        row = cursor.fetchone()
        return self._message_from_row(row) if row else None

    def list_messages(
        self,
        conversation_id: str,
        *,
        limit: int = 500,
    ) -> list[StoredMessage]:
        safe_limit = min(max(limit, 1), 2000)
        cursor = self._execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            LIMIT ?
            """,
            (conversation_id, safe_limit),
        )
        return [self._message_from_row(row) for row in cursor.fetchall()]

    def create_task(
        self,
        conversation_id: str,
        input_text: str,
        request_id: str,
    ) -> AgentTaskRecord:
        now = _as_text(_utcnow())
        task_id = uuid4().hex
        self._execute(
            """
            INSERT INTO agent_tasks (
                id, conversation_id, request_id, status, input_text,
                created_at, updated_at
            )
            VALUES (?, ?, ?, 'pending', ?, ?, ?)
            """,
            (task_id, conversation_id, request_id, input_text, now, now),
        )
        task = self.get_task(task_id)
        assert task is not None
        return task

    def mark_task_running(self, task_id: str) -> AgentTaskRecord:
        now = _as_text(_utcnow())
        cursor = self._execute(
            """
            UPDATE agent_tasks
            SET status = 'running', started_at = ?, updated_at = ?
            WHERE id = ? AND status = 'pending'
            """,
            (now, now, task_id),
        )
        if cursor.rowcount == 0:
            task = self.get_task(task_id)
            if task is None:
                raise PersistenceError("task does not exist")
            if task.status != "running":
                raise PersistenceError("task cannot transition to running")
            return task
        task = self.get_task(task_id)
        assert task is not None
        return task

    def complete_task(
        self,
        task_id: str,
        *,
        output_text: str,
        steps: list[dict[str, Any]],
        usage: dict[str, int],
        model_calls: int,
    ) -> AgentTaskRecord:
        task = self.get_task(task_id)
        if task is None:
            raise PersistenceError("task does not exist")
        if task.status == "completed":
            return task
        now = _as_text(_utcnow())
        self._execute(
            """
            UPDATE agent_tasks
            SET status = 'completed', output_text = ?, error_code = NULL,
                error_message = NULL, steps_json = ?, usage_json = ?,
                model_calls = ?, updated_at = ?, finished_at = ?
            WHERE id = ?
            """,
            (
                output_text,
                json.dumps(steps, ensure_ascii=False),
                json.dumps(usage, ensure_ascii=False),
                model_calls,
                now,
                now,
                task_id,
            ),
        )
        self._execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, task.conversation_id),
        )
        updated = self.get_task(task_id)
        assert updated is not None
        return updated

    def fail_task(
        self,
        task_id: str,
        *,
        error_code: str,
        error_message: str = "",
        steps: list[dict[str, Any]] | None = None,
        usage: dict[str, int] | None = None,
        model_calls: int = 0,
    ) -> AgentTaskRecord:
        task = self.get_task(task_id)
        if task is None:
            raise PersistenceError("task does not exist")
        if task.status == "failed":
            return task
        now = _as_text(_utcnow())
        self._execute(
            """
            UPDATE agent_tasks
            SET status = 'failed', error_code = ?, error_message = ?,
                steps_json = ?, usage_json = ?, model_calls = ?,
                updated_at = ?, finished_at = ?
            WHERE id = ?
            """,
            (
                error_code,
                error_message,
                json.dumps(steps or [], ensure_ascii=False),
                json.dumps(usage or {}, ensure_ascii=False),
                model_calls,
                now,
                now,
                task_id,
            ),
        )
        self._execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, task.conversation_id),
        )
        updated = self.get_task(task_id)
        assert updated is not None
        return updated

    def get_task(self, task_id: str) -> AgentTaskRecord | None:
        cursor = self._execute(
            "SELECT * FROM agent_tasks WHERE id = ?",
            (task_id,),
        )
        row = cursor.fetchone()
        return self._task_from_row(row) if row else None

    def list_tasks(self, conversation_id: str) -> list[AgentTaskRecord]:
        cursor = self._execute(
            """
            SELECT * FROM agent_tasks
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (conversation_id,),
        )
        return [self._task_from_row(row) for row in cursor.fetchall()]

    @staticmethod
    def _conversation_from_row(row: sqlite3.Row) -> ConversationRecord:
        return ConversationRecord(
            id=row["id"],
            title=row["title"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    @staticmethod
    def _message_from_row(row: sqlite3.Row) -> StoredMessage:
        return StoredMessage(
            id=row["id"],
            conversation_id=row["conversation_id"],
            role=row["role"],
            content=row["content"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    @staticmethod
    def _task_from_row(row: sqlite3.Row) -> AgentTaskRecord:
        return AgentTaskRecord(
            id=row["id"],
            conversation_id=row["conversation_id"],
            request_id=row["request_id"],
            status=row["status"],
            input_text=row["input_text"],
            output_text=row["output_text"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            steps=json.loads(row["steps_json"] or "[]"),
            usage=json.loads(row["usage_json"] or "{}"),
            model_calls=row["model_calls"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            started_at=(
                datetime.fromisoformat(row["started_at"])
                if row["started_at"]
                else None
            ),
            finished_at=(
                datetime.fromisoformat(row["finished_at"])
                if row["finished_at"]
                else None
            ),
        )
