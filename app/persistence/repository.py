"""Thread-safe SQLite repository using only the Python standard library."""

from __future__ import annotations

import json
import math
import sqlite3
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.persistence.models import (
    AgentTaskRecord,
    ApprovalListSummaryRecord,
    ApprovalStatus,
    ApprovalSummaryRecord,
    ConversationRecord,
    ConversationSnapshot,
    StoredMessage,
    TaskListSummaryRecord,
    TaskStatus,
    ToolApprovalRecord,
    ToolIdempotencyRecord,
)

# Shared upper bound for every pagination offset. The API rejects larger
# values with 422; the repository clamps to the same bound so direct
# callers cannot push an offset past SQLite's signed 64-bit INTEGER
# range and raise OverflowError. 1,000,000 is 500 pages at the largest
# page size (2000), far beyond this starter's scale.
MAX_PAGINATION_OFFSET = 1_000_000

# Every approval status the list endpoint may filter by.  The API
# rejects anything else with 422; the repository re-checks so
# direct callers cannot smuggle an unknown status into the query.
APPROVAL_STATUSES: frozenset[str] = frozenset(
    {"pending", "executing", "approved", "rejected", "failed"}
)

# Same guard for the task list status filter.
TASK_STATUSES: frozenset[str] = frozenset(
    {
        "pending",
        "running",
        "awaiting_approval",
        "completed",
        "failed",
    }
)

AGENT_TASKS_DEFINITION = """
CREATE TABLE IF NOT EXISTS agent_tasks (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    request_id TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN (
            'pending', 'running', 'awaiting_approval', 'completed', 'failed'
        )),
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
"""

SCHEMA = f"""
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

{AGENT_TASKS_DEFINITION}

CREATE INDEX IF NOT EXISTS idx_tasks_conversation
    ON agent_tasks(conversation_id, created_at);

CREATE TABLE IF NOT EXISTS tool_approvals (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES agent_tasks(id) ON DELETE CASCADE,
    conversation_id TEXT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    tool_call_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN (
            'pending', 'executing', 'approved', 'rejected', 'failed'
        )),
    result TEXT,
    error_code TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT,
    operation_key TEXT,
    decided_at TEXT,
    decided_by TEXT
);

CREATE INDEX IF NOT EXISTS idx_approvals_task
    ON tool_approvals(task_id, created_at);

CREATE TABLE IF NOT EXISTS tool_idempotency (
    operation_key TEXT PRIMARY KEY,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN ('in_progress', 'completed', 'failed')),
    result TEXT,
    error_code TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_idempotency_status_updated
    ON tool_idempotency(status, updated_at);
"""


def _summarize_recorded_arguments(
    arguments: dict[str, Any], limit: int
) -> dict[str, Any]:
    """Bound a recorded arguments copy with an explicit marker.

    Mirrors ``app.agent.runtime.summarize_arguments`` without
    importing the agent layer into persistence.  Only the recorded
    copy is bounded; the approval row itself is untouched.
    """
    serialized = json.dumps(
        arguments,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    if len(serialized) <= limit:
        return arguments
    summary: dict[str, Any] = {
        "__truncated__": True,
        "original_chars": len(serialized),
        "limit_chars": limit,
        "argument_count": len(arguments),
        "preview": "",
    }
    overhead = len(
        json.dumps(summary, ensure_ascii=False, separators=(",", ":"))
    )
    preview = serialized[: max(0, limit - overhead)]
    while preview:
        summary["preview"] = preview
        excess = (
            len(
                json.dumps(
                    summary, ensure_ascii=False, separators=(",", ":")
                )
            )
            - limit
        )
        if excess <= 0:
            break
        preview = preview[: max(0, len(preview) - excess)]
    summary["preview"] = preview
    return summary


DEFAULT_APPROVAL_TTL_SECONDS = 86_400
APPROVAL_EXPIRED_ERROR_CODE = "TOOL_APPROVAL_EXPIRED"
APPROVAL_EXPIRED_ERROR_MESSAGE = (
    "approval expired before a decision was made; "
    "the tool was not executed"
)


def validate_approval_ttl_seconds(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("approval_ttl_seconds must be an integer")
    if not 1 <= value <= 2_592_000:
        raise ValueError(
            "approval_ttl_seconds must be between 1 and 2592000"
        )
    return value


# Terminal idempotency records are the deduplication window for
# side-effect tools: while a record lives, an identical approval
# replays its recorded outcome instead of executing again.  The
# 30-day default is deliberately conservative; pruning a record
# re-opens execution for identical arguments (see
# ``reconcile_interrupted_work``).
DEFAULT_IDEMPOTENCY_RETENTION_SECONDS = 2_592_000
MAX_IDEMPOTENCY_RETENTION_SECONDS = 31_536_000


def validate_idempotency_retention_seconds(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(
            "idempotency_retention_seconds must be an integer"
        )
    if not 1 <= value <= MAX_IDEMPOTENCY_RETENTION_SECONDS:
        raise ValueError(
            "idempotency_retention_seconds must be between 1 and "
            f"{MAX_IDEMPOTENCY_RETENTION_SECONDS}"
        )
    return value


# Opt-in retention for terminal history (tasks, approvals,
# messages), in days.  There is deliberately no default sweep:
# the setting that enables it defaults to 0 (disabled) and the
# CLI requires an explicit --days, so history is only ever
# deleted when an operator asked for exactly that.  The cap is
# a sanity bound against unit mistakes (seconds passed as days
# would otherwise silently mean "keep everything" or, inverted,
# a typo could mean "delete almost everything").
MAX_RETENTION_DAYS = 3650


def validate_retention_days(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("retention_days must be an integer")
    if not 1 <= value <= MAX_RETENTION_DAYS:
        raise ValueError(
            f"retention_days must be between 1 and {MAX_RETENTION_DAYS}"
        )
    return value


def validate_decided_by(value: str | None) -> str | None:
    """Return the normalized audit principal or raise ``ValueError``.

    ``None`` means no human decision is being recorded (system
    terminalization, legacy rows).  A recorded principal is a short
    label — ``anonymous`` or a token fingerprint — never a
    credential: bounded length and no control characters keep it
    safe to store, return, and log.  The value is never echoed in
    the error.
    """
    if value is None:
        return None
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 128
        or any(ord(char) < 0x20 or ord(char) == 0x7F for char in value)
    ):
        raise ValueError(
            "decided_by must be a non-blank label of at most 128 "
            "characters without control characters"
        )
    return value.strip()


class PersistenceError(Exception):
    """Stable application error for storage failures."""


class ConversationBusyError(Exception):
    """The conversation already has an active task.

    Raised by ``prepare_execution`` when another task in the same
    conversation is still ``pending``/``running`` or parked in
    ``awaiting_approval``, and by ``delete_conversation`` when an
    active task forbids deletion.  This is a classified conflict (HTTP
    409), not a storage failure, so it deliberately does not
    subclass :class:`PersistenceError`: callers must not map it to
    503 or retry it as a transient persistence problem.  Nothing
    was written when this is raised.
    """

    def __init__(
        self,
        conversation_id: str,
        *,
        active_task_id: str,
        active_status: str,
    ) -> None:
        super().__init__(
            "conversation already has an active task "
            f"({active_status})"
        )
        self.conversation_id = conversation_id
        self.active_task_id = active_task_id
        self.active_status = active_status


# Stored JSON columns (steps/usage/arguments) are written by this
# process, so a row that does not parse back under the same rules the
# writer enforces is corruption, not user input to degrade around.
# Policy is fail-closed: raise PersistenceError (mapped to
# 503 PERSISTENCE_ERROR) instead of substituting empty steps/usage or
# empty approval arguments, which would hide data loss or execute a
# tool with arguments nobody approved.  The strictness mirrors the
# provider JSON loader without importing the model layer here:
# non-finite numbers are rejected, integer literals are capped at
# 1000 digits, and nesting is capped well below the depth where
# Python-level serialization (pydantic/FastAPI) would recurse out.
# Errors name the column only; stored content is never echoed or
# chained, since arguments may contain secrets.
MAX_STORED_JSON_INTEGER_DIGITS = 1000
MAX_STORED_JSON_DEPTH = 100


def _reject_stored_json_constant(value: str) -> Any:
    raise ValueError(f"non-finite JSON number: {value}")


def _parse_stored_json_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("JSON number is outside the finite float range")
    return value


def _parse_stored_json_int(text: str) -> int:
    if len(text.lstrip("-")) > MAX_STORED_JSON_INTEGER_DIGITS:
        raise ValueError("JSON integer literal is too large")
    return int(text)


def _stored_json_depth(value: Any) -> int:
    """Nesting depth of a parsed JSON value, computed iteratively."""
    depth = 0
    stack: list[tuple[Any, int]] = [(value, 1)]
    while stack:
        current, level = stack.pop()
        if isinstance(current, dict):
            depth = max(depth, level)
            stack.extend((item, level + 1) for item in current.values())
        elif isinstance(current, list):
            depth = max(depth, level)
            stack.extend((item, level + 1) for item in current)
    return depth


def _loads_stored_json(
    raw: Any,
    default: Any,
    *,
    expected: type,
    column: str,
) -> Any:
    """Parse one stored JSON column or raise PersistenceError.

    ``None``/empty text keeps the historical default.  Anything else
    must be strict JSON of the expected top-level shape within the
    depth bound; decode errors, deep nesting, oversized integers,
    non-finite numbers, and wrong shapes are all corruption.
    """
    if raw is None or raw == "":
        return default
    try:
        value = json.loads(
            raw,
            parse_constant=_reject_stored_json_constant,
            parse_float=_parse_stored_json_float,
            parse_int=_parse_stored_json_int,
        )
    except (TypeError, ValueError, RecursionError):
        raise PersistenceError(
            f"stored {column} is corrupt"
        ) from None
    if not isinstance(value, expected) or (
        _stored_json_depth(value) > MAX_STORED_JSON_DEPTH
    ):
        raise PersistenceError(f"stored {column} is corrupt")
    return value


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_text(value: datetime) -> str:
    return value.isoformat()


def _is_older_than(raw: Any, cutoff: datetime) -> bool:
    """True only for a parseable aware timestamp before ``cutoff``.

    Retention pruning fails closed on timestamps it cannot
    interpret: unparseable, naive (no offset to compare against
    the UTC cutoff), non-text, and future values all keep the
    row.  Deleting history on a guessed timestamp would be
    irreversible, while keeping a row one sweep longer is not.
    """
    if not isinstance(raw, str):
        return False
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return False
    if parsed.tzinfo is None:
        return False
    return parsed < cutoff


def _migrate_agent_tasks(connection: sqlite3.Connection) -> None:
    row = connection.execute(
        """
        SELECT sql FROM sqlite_master
        WHERE type = 'table' AND name = 'agent_tasks'
        """
    ).fetchone()
    if row is None or "'awaiting_approval'" in (row["sql"] or ""):
        return
    table_definition = AGENT_TASKS_DEFINITION.replace(
        "CREATE TABLE IF NOT EXISTS",
        "CREATE TABLE",
    )
    connection.executescript(
        f"""
        ALTER TABLE agent_tasks RENAME TO agent_tasks_legacy;
        {table_definition}
        INSERT INTO agent_tasks (
            id, conversation_id, request_id, status, input_text, output_text,
            error_code, error_message, steps_json, usage_json, model_calls,
            created_at, updated_at, started_at, finished_at
        )
        SELECT
            id, conversation_id, request_id, status, input_text, output_text,
            error_code, error_message, steps_json, usage_json, model_calls,
            created_at, updated_at, started_at, finished_at
        FROM agent_tasks_legacy;
        DROP TABLE agent_tasks_legacy;
        """
    )


def _migrate_tool_approvals(
    connection: sqlite3.Connection,
    approval_ttl_seconds: int,
) -> None:
    """Add later ``tool_approvals`` columns to older databases.

    ``expires_at`` is backfilled (see below); ``operation_key`` and
    ``decided_by`` stay NULL on legacy rows.

    Legacy rows get ``created_at + TTL`` so a pending approval parked
    before the upgrade expires on the same schedule as a new one
    instead of hanging forever; already-decided rows only gain the
    informational timestamp.
    """
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(tool_approvals)")
    }
    if not columns:
        return
    if "expires_at" not in columns:
        connection.execute(
            "ALTER TABLE tool_approvals ADD COLUMN expires_at TEXT"
        )
    if "operation_key" not in columns:
        # Links an executing approval to its idempotency record so a
        # crash after the operation finished can be repaired from the
        # recorded outcome.  Legacy rows stay NULL (unlinked) and keep
        # the interrupted/unknown-outcome reconciliation semantics.
        connection.execute(
            "ALTER TABLE tool_approvals ADD COLUMN operation_key TEXT"
        )
    if "decided_by" not in columns:
        # Audit principal for the approve/reject decision.  Legacy
        # rows stay NULL: who decided them was never recorded and
        # must not be fabricated after the fact.
        connection.execute(
            "ALTER TABLE tool_approvals ADD COLUMN decided_by TEXT"
        )
    rows = connection.execute(
        """
        SELECT id, created_at FROM tool_approvals
        WHERE expires_at IS NULL
        """
    ).fetchall()
    for row in rows:
        try:
            created_at = datetime.fromisoformat(row["created_at"])
        except (TypeError, ValueError):
            continue
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        expires_at = created_at + timedelta(seconds=approval_ttl_seconds)
        connection.execute(
            "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
            (_as_text(expires_at), row["id"]),
        )


class SQLiteRepository:
    def __init__(
        self,
        database_path: str | Path,
        *,
        approval_ttl_seconds: int = DEFAULT_APPROVAL_TTL_SECONDS,
        idempotency_retention_seconds: int = (
            DEFAULT_IDEMPOTENCY_RETENTION_SECONDS
        ),
    ) -> None:
        self.database_path = str(database_path)
        self.approval_ttl_seconds = validate_approval_ttl_seconds(
            approval_ttl_seconds
        )
        self.idempotency_retention_seconds = (
            validate_idempotency_retention_seconds(
                idempotency_retention_seconds
            )
        )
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
            connection.execute("PRAGMA busy_timeout=5000")
            connection.execute("PRAGMA foreign_keys=OFF")
            _migrate_agent_tasks(connection)
            connection.executescript(SCHEMA)
            _migrate_tool_approvals(connection, self.approval_ttl_seconds)
            connection.commit()
            connection.execute("PRAGMA foreign_keys=ON")
        except (OSError, sqlite3.Error) as exc:
            raise PersistenceError("database initialization failed") from exc
        self._connection = connection
        return connection

    def close(self) -> None:
        with self._lock:
            if self._connection is not None:
                self._connection.close()
                self._connection = None

    def check_writable(self) -> None:
        """Prove the database accepts writes, persisting nothing.

        A probe row is inserted into ``conversations`` inside a
        ``BEGIN IMMEDIATE`` transaction that is always rolled
        back, so the check exercises the real write path (write
        lock, schema, page allocation) without leaving a row
        behind or ever becoming visible to other connections.
        A read-only file, a write lock held past the busy
        timeout, a corrupt database, or a missing schema raises
        :class:`PersistenceError` instead of returning.  The
        repository lock is held throughout, so no other thread
        can observe the uncommitted probe through this
        connection either.
        """
        with self._lock:
            connection = self._connect()
            now = _as_text(_utcnow())
            try:
                connection.execute("BEGIN IMMEDIATE")
                try:
                    connection.execute(
                        """
                        INSERT INTO conversations
                            (id, title, created_at, updated_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (uuid4().hex, "readiness-probe", now, now),
                    )
                finally:
                    connection.rollback()
            except sqlite3.Error as exc:
                raise PersistenceError(
                    "database writability check failed"
                ) from exc

    def _execute(
        self,
        statement: str,
        parameters: tuple[Any, ...] = (),
    ) -> int:
        with self._lock:
            connection = self._connect()
            try:
                with connection:
                    cursor = connection.execute(statement, parameters)
                    return cursor.rowcount
            except sqlite3.Error as exc:
                raise PersistenceError("database operation failed") from exc

    def _fetch_one(
        self,
        statement: str,
        parameters: tuple[Any, ...] = (),
    ) -> sqlite3.Row | None:
        with self._lock:
            connection = self._connect()
            try:
                with connection:
                    return connection.execute(statement, parameters).fetchone()
            except sqlite3.Error as exc:
                raise PersistenceError("database operation failed") from exc

    def _fetch_all(
        self,
        statement: str,
        parameters: tuple[Any, ...] = (),
    ) -> list[sqlite3.Row]:
        with self._lock:
            connection = self._connect()
            try:
                with connection:
                    return connection.execute(statement, parameters).fetchall()
            except sqlite3.Error as exc:
                raise PersistenceError("database operation failed") from exc

    def _transaction(
        self,
        operation: Callable[[sqlite3.Connection], Any],
        *,
        immediate: bool = False,
    ) -> Any:
        with self._lock:
            connection = self._connect()
            try:
                if immediate:
                    # Take the write lock before the operation's
                    # first read, so a check-then-insert sequence
                    # is atomic against other processes sharing
                    # this database file.  A deferred transaction
                    # would let two processes both pass the check
                    # before either writes.  ``with connection``
                    # below still commits on success and rolls
                    # back on any exception (including classified
                    # non-sqlite errors such as
                    # ConversationBusyError).
                    connection.execute("BEGIN IMMEDIATE")
                with connection:
                    return operation(connection)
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
        row = self._fetch_one(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        )
        return self._conversation_from_row(row) if row else None

    def list_conversations(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        query: str | None = None,
    ) -> list[ConversationRecord]:
        """List conversations, optionally filtered by title substring.

        ``query`` is stripped; ``None`` or a blank term lists
        everything.  Matching is a parameterized ``LIKE`` with the
        wildcard characters ``%``/``_`` and the escape character
        itself escaped, so the term always matches literally — a
        search for ``100%`` or for injection-shaped text such as
        ``' OR 1=1 --`` can only match titles containing that exact
        text.  SQLite ``LIKE`` folds case for ASCII letters only;
        other scripts match exactly.  Filtering happens in SQL
        before ``LIMIT``/``OFFSET``, so pagination and the
        ``updated_at`` ordering are identical to the unfiltered
        listing.
        """
        safe_limit = min(max(limit, 1), 200)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        term = (query or "").strip()
        if not term:
            rows = self._fetch_all(
                """
                SELECT * FROM conversations
                ORDER BY updated_at DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (safe_limit, safe_offset),
            )
        else:
            escaped = (
                term.replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            rows = self._fetch_all(
                """
                SELECT * FROM conversations
                WHERE title LIKE ? ESCAPE '\\'
                ORDER BY updated_at DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (f"%{escaped}%", safe_limit, safe_offset),
            )
        return [self._conversation_from_row(row) for row in rows]

    def rename_conversation(
        self,
        conversation_id: str,
        title: str,
    ) -> ConversationRecord | None:
        """Rename a conversation and bump ``updated_at``, atomically.

        The title is stripped of surrounding whitespace and must
        then be non-blank and at most 200 characters — the same
        bound creation enforces — otherwise :class:`ValueError` is
        raised and nothing is written.  Unlike creation, a blank
        title never falls back to the default: an explicit rename
        to nothing is a caller error.  Returns the updated record,
        or ``None`` when the conversation does not exist.  The
        update and the read-back run in one immediate transaction,
        so the returned record is exactly what this rename wrote,
        even against another process sharing the database file.
        """
        normalized_title = title.strip()
        if not normalized_title:
            raise ValueError("title must not be blank")
        if len(normalized_title) > 200:
            raise ValueError("title must be at most 200 characters")
        now = _as_text(_utcnow())

        def operation(
            connection: sqlite3.Connection,
        ) -> ConversationRecord | None:
            changed = connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
                """,
                (normalized_title, now, conversation_id),
            )
            if changed.rowcount != 1:
                return None
            row = connection.execute(
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row is None:  # pragma: no cover - same-transaction read
                raise PersistenceError("conversation does not exist")
            return self._conversation_from_row(row)

        return self._transaction(operation, immediate=True)

    def delete_conversation(
        self,
        conversation_id: str,
    ) -> dict[str, int] | None:
        """Delete a conversation and everything it owns, atomically.

        The conversation row, its messages, its tasks, and its
        approvals are removed in one immediate transaction, so a
        failure midway rolls every row back instead of leaving a
        half-deleted history.  The cascade is explicit (approvals,
        then tasks, then messages, then the conversation) rather
        than relying on ``ON DELETE CASCADE`` alone, so the deleted
        counts are exact and approvals linked through their task
        are removed even if their stored conversation id disagrees.
        Returns the per-table deleted counts, or ``None`` when the
        conversation does not exist (nothing written).

        Active-work guard: while any task in the conversation is
        ``pending``/``running`` or parked in
        ``awaiting_approval``, :class:`ConversationBusyError` is
        raised and nothing is deleted — deleting under a running
        turn or an undecided approval would orphan work whose
        outcome is still landing.  The check runs inside the same
        immediate transaction as the deletes, so it is atomic
        against other processes: a concurrent prepare either lands
        first (this delete then conflicts) or finds the
        conversation gone.  A due pending approval is lazily
        expired first, mirroring ``prepare_execution``, so an
        approval whose TTL passed does not block deletion forever;
        if another active task still blocks, the expiry rolls back
        with the rest of the transaction.

        Tool idempotency records are deliberately retained: they
        are the global deduplication window for side-effect tools,
        carry no conversation link, and deleting one would re-open
        execution of an identical approved action.  They leave
        only through the retention sweep.  Deletion is
        irreversible and does not undo tool side effects that
        already executed.
        """
        now_datetime = _utcnow()

        def operation(
            connection: sqlite3.Connection,
        ) -> dict[str, int] | None:
            row = connection.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row is None:
                return None
            # Expire due pending approvals before the busy check,
            # exactly as prepare does (see docstring).
            pending_ids = [
                approval_row["id"]
                for approval_row in connection.execute(
                    """
                    SELECT id FROM tool_approvals
                    WHERE conversation_id = ?
                      AND status = 'pending'
                      AND expires_at IS NOT NULL
                    ORDER BY created_at ASC, rowid ASC
                    """,
                    (conversation_id,),
                ).fetchall()
            ]
            for pending_id in pending_ids:
                self._expire_pending_approval(
                    connection, pending_id, now_datetime
                )
            active = connection.execute(
                """
                SELECT id, status FROM agent_tasks
                WHERE conversation_id = ?
                  AND status IN (
                      'pending', 'running', 'awaiting_approval'
                  )
                ORDER BY created_at ASC, rowid ASC
                LIMIT 1
                """,
                (conversation_id,),
            ).fetchone()
            if active is not None:
                raise ConversationBusyError(
                    conversation_id,
                    active_task_id=active["id"],
                    active_status=active["status"],
                )
            approvals = connection.execute(
                """
                DELETE FROM tool_approvals
                WHERE conversation_id = ?
                   OR task_id IN (
                       SELECT id FROM agent_tasks
                       WHERE conversation_id = ?
                   )
                """,
                (conversation_id, conversation_id),
            )
            tasks = connection.execute(
                "DELETE FROM agent_tasks WHERE conversation_id = ?",
                (conversation_id,),
            )
            messages = connection.execute(
                "DELETE FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            )
            deleted = connection.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )
            if deleted.rowcount != 1:
                raise PersistenceError("conversation does not exist")
            return {
                "approvals": approvals.rowcount,
                "tasks": tasks.rowcount,
                "messages": messages.rowcount,
            }

        return self._transaction(operation, immediate=True)

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
    ) -> StoredMessage:
        """Append a message and bump the conversation timestamp atomically.

        The existence check, the message insert, and the
        ``updated_at`` update land in one immediate transaction.
        Previously the insert and the update committed separately,
        so a failure in the update left the message persisted
        behind a raised error — retrying duplicated it and the
        conversation ordering never moved — and a missing
        conversation surfaced only as a generic foreign-key
        storage failure.  Now a missing conversation raises
        ``PersistenceError: conversation does not exist`` and any
        mid-write failure rolls everything back, so a retry after
        an error stores the message exactly once.
        """
        now = _as_text(_utcnow())
        message_id = uuid4().hex

        def operation(connection: sqlite3.Connection) -> None:
            row = connection.execute(
                "SELECT id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row is None:
                raise PersistenceError("conversation does not exist")
            connection.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (message_id, conversation_id, role, content, now),
            )
            changed = connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            if changed.rowcount != 1:
                raise PersistenceError("conversation does not exist")

        self._transaction(operation, immediate=True)
        message = self.get_message(message_id)
        assert message is not None
        return message

    def get_message(self, message_id: str) -> StoredMessage | None:
        row = self._fetch_one(
            "SELECT * FROM messages WHERE id = ?",
            (message_id,),
        )
        return self._message_from_row(row) if row else None

    def list_messages(
        self,
        conversation_id: str,
        *,
        limit: int = 500,
        offset: int = 0,
    ) -> list[StoredMessage]:
        safe_limit = min(max(limit, 1), 2000)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        rows = self._fetch_all(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            LIMIT ? OFFSET ?
            """,
            (conversation_id, safe_limit, safe_offset),
        )
        return [self._message_from_row(row) for row in rows]

    def count_messages(self, conversation_id: str) -> int:
        row = self._fetch_one(
            "SELECT COUNT(*) AS total FROM messages WHERE conversation_id = ?",
            (conversation_id,),
        )
        return int(row["total"]) if row else 0

    def prepare_execution(
        self,
        text: str,
        request_id: str,
        conversation_id: str | None = None,
    ) -> tuple[ConversationRecord, AgentTaskRecord] | None:
        """Create a running task and its user message atomically.

        When ``conversation_id`` is omitted a new conversation is
        created in the same transaction; when it is given but does
        not exist, ``None`` is returned and nothing is written.  Any
        failure rolls the whole preparation back, so a failed prepare
        never leaves an orphan ``running``/``pending`` task, an empty
        new conversation, or a user message without its task.

        Cross-process guard: when the conversation already has an
        active task (``pending``/``running``, or parked in
        ``awaiting_approval``), :class:`ConversationBusyError` is
        raised and nothing is written.  The in-process turn lock
        serializes turns inside one process, but two processes
        sharing this database have no shared lock; without this
        check both would persist their user message up front and
        interleave history in completion order.  The check runs in
        an immediate write transaction so check-and-insert is
        atomic against other processes, not a race both can pass.
        A due pending approval is lazily expired first (same
        transaction), so an awaiting task whose TTL passed does not
        block the conversation forever; a still-pending approval
        blocks new turns until it is approved, rejected, or
        expires, which keeps the approval's assistant message from
        landing after a later turn.  Approval decisions themselves
        never call prepare, so they are not blocked by their own
        awaiting task.  A ``running`` task left by a crashed process
        blocks until startup reconciliation fails it before serving
        (see ``reconcile_interrupted_work``), which is the intended
        fail-closed outcome rather than interleaving with work whose
        outcome is unknown.
        """
        now_datetime = _utcnow()
        now = _as_text(now_datetime)
        new_conversation_id = uuid4().hex
        task_id = uuid4().hex
        message_id = uuid4().hex
        title = (text[:80].strip() or "新会话")[:200]

        def operation(connection: sqlite3.Connection) -> str | None:
            if conversation_id:
                row = connection.execute(
                    "SELECT id FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()
                if row is None:
                    return None
                resolved_id = conversation_id
                # Expire due pending approvals in this conversation
                # before the busy check (see docstring).
                pending_ids = [
                    approval_row["id"]
                    for approval_row in connection.execute(
                        """
                        SELECT id FROM tool_approvals
                        WHERE conversation_id = ?
                          AND status = 'pending'
                          AND expires_at IS NOT NULL
                        ORDER BY created_at ASC, rowid ASC
                        """,
                        (resolved_id,),
                    ).fetchall()
                ]
                for pending_id in pending_ids:
                    self._expire_pending_approval(
                        connection, pending_id, now_datetime
                    )
                active = connection.execute(
                    """
                    SELECT id, status FROM agent_tasks
                    WHERE conversation_id = ?
                      AND status IN (
                          'pending', 'running', 'awaiting_approval'
                      )
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT 1
                    """,
                    (resolved_id,),
                ).fetchone()
                if active is not None:
                    raise ConversationBusyError(
                        resolved_id,
                        active_task_id=active["id"],
                        active_status=active["status"],
                    )
            else:
                resolved_id = new_conversation_id
                connection.execute(
                    """
                    INSERT INTO conversations (
                        id, title, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (resolved_id, title, now, now),
                )
            connection.execute(
                """
                INSERT INTO agent_tasks (
                    id, conversation_id, request_id, status, input_text,
                    created_at, updated_at, started_at
                )
                VALUES (?, ?, ?, 'running', ?, ?, ?, ?)
                """,
                (task_id, resolved_id, request_id, text, now, now, now),
            )
            connection.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, created_at
                )
                VALUES (?, ?, 'user', ?, ?)
                """,
                (message_id, resolved_id, text, now),
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, resolved_id),
            )
            return resolved_id

        resolved_id = self._transaction(operation, immediate=True)
        if resolved_id is None:
            return None
        conversation = self.get_conversation(resolved_id)
        task = self.get_task(task_id)
        assert conversation is not None
        assert task is not None
        return conversation, task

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
        changed = self._execute(
            """
            UPDATE agent_tasks
            SET status = 'running', started_at = ?, updated_at = ?
            WHERE id = ? AND status = 'pending'
            """,
            (now, now, task_id),
        )
        if not changed:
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
        now = _as_text(_utcnow())
        steps_json = json.dumps(steps, ensure_ascii=False)
        usage_json = json.dumps(usage, ensure_ascii=False)

        def operation(connection: sqlite3.Connection) -> None:
            cursor = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'completed', output_text = ?, error_code = NULL,
                    error_message = NULL, steps_json = ?, usage_json = ?,
                    model_calls = ?, updated_at = ?, finished_at = ?
                WHERE id = ?
                  AND status IN ('pending', 'running', 'awaiting_approval')
                """,
                (
                    output_text,
                    steps_json,
                    usage_json,
                    model_calls,
                    now,
                    now,
                    task_id,
                ),
            )
            if cursor.rowcount:
                connection.execute(
                    """
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = (
                        SELECT conversation_id
                        FROM agent_tasks
                        WHERE id = ?
                    )
                    """,
                    (now, task_id),
                )

        self._transaction(operation)
        task = self.get_task(task_id)
        if task is None:
            raise PersistenceError("task does not exist")
        return task

    def complete_task_with_message(
        self,
        task_id: str,
        conversation_id: str,
        *,
        output_text: str,
        steps: list[dict[str, Any]],
        usage: dict[str, int],
        model_calls: int,
    ) -> tuple[AgentTaskRecord, bool]:
        """Complete a task and record its assistant message atomically.

        The assistant message insert, the task completion, and the
        conversation timestamp update land in one transaction,
        mirroring :meth:`finalize_approval_task`.  A failure
        anywhere rolls all three back, so the conversation never
        shows an answer attached to a still-running task and
        retrying completion cannot duplicate the message.
        Repeating completion for an already-completed task is a
        no-op returning ``changed=False``; a failed task or a
        conversation mismatch raises and writes nothing.  The
        transaction is immediate, so a concurrent duplicate
        completion from another process serializes behind the
        winner and then observes ``completed`` — the same no-op —
        instead of losing its guarded update after inserting and
        misreporting a storage failure.
        """
        now = _as_text(_utcnow())
        steps_json = json.dumps(steps, ensure_ascii=False)
        usage_json = json.dumps(usage, ensure_ascii=False)

        def operation(connection: sqlite3.Connection) -> bool:
            row = connection.execute(
                """
                SELECT conversation_id, status
                FROM agent_tasks
                WHERE id = ?
                """,
                (task_id,),
            ).fetchone()
            if row is None:
                raise PersistenceError("task does not exist")
            if row["conversation_id"] != conversation_id:
                raise PersistenceError(
                    "task does not belong to the conversation"
                )
            if row["status"] == "completed":
                return False
            if row["status"] not in {
                "pending",
                "running",
                "awaiting_approval",
            }:
                raise PersistenceError(
                    "task cannot transition to completed"
                )
            connection.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, created_at
                )
                VALUES (?, ?, 'assistant', ?, ?)
                """,
                (uuid4().hex, conversation_id, output_text, now),
            )
            changed = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'completed', output_text = ?,
                    error_code = NULL, error_message = NULL,
                    steps_json = ?, usage_json = ?, model_calls = ?,
                    updated_at = ?, finished_at = ?
                WHERE id = ?
                  AND status IN (
                      'pending', 'running', 'awaiting_approval'
                  )
                """,
                (
                    output_text,
                    steps_json,
                    usage_json,
                    model_calls,
                    now,
                    now,
                    task_id,
                ),
            )
            if changed.rowcount != 1:
                raise PersistenceError(
                    "task completion lost a concurrent update"
                )
            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
                """,
                (now, conversation_id),
            )
            return True

        changed = self._transaction(operation, immediate=True)
        task = self.get_task(task_id)
        assert task is not None
        return task, changed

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
        now = _as_text(_utcnow())
        steps_json = json.dumps(steps or [], ensure_ascii=False)
        usage_json = json.dumps(usage or {}, ensure_ascii=False)

        def operation(connection: sqlite3.Connection) -> None:
            cursor = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'failed', error_code = ?, error_message = ?,
                    steps_json = ?, usage_json = ?, model_calls = ?,
                    updated_at = ?, finished_at = ?
                WHERE id = ?
                  AND status IN ('pending', 'running', 'awaiting_approval')
                """,
                (
                    error_code,
                    error_message,
                    steps_json,
                    usage_json,
                    model_calls,
                    now,
                    now,
                    task_id,
                ),
            )
            if cursor.rowcount:
                connection.execute(
                    """
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = (
                        SELECT conversation_id
                        FROM agent_tasks
                        WHERE id = ?
                    )
                    """,
                    (now, task_id),
                )

        self._transaction(operation)
        task = self.get_task(task_id)
        if task is None:
            raise PersistenceError("task does not exist")
        return task

    def get_task(self, task_id: str) -> AgentTaskRecord | None:
        # Lazy expiry: a due pending approval terminalizes (with its
        # awaiting task) before the read, so a long-lived process
        # never reports an expired approval's task as still awaiting.
        self._expire_due_pending_approvals(task_id=task_id)
        row = self._fetch_one(
            "SELECT * FROM agent_tasks WHERE id = ?",
            (task_id,),
        )
        return self._task_from_row(row) if row else None

    def list_tasks(
        self,
        conversation_id: str,
        *,
        limit: int = 500,
        offset: int = 0,
    ) -> list[AgentTaskRecord]:
        self._expire_due_pending_approvals(conversation_id=conversation_id)
        safe_limit = min(max(limit, 1), 2000)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        rows = self._fetch_all(
            """
            SELECT * FROM agent_tasks
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            LIMIT ? OFFSET ?
            """,
            (conversation_id, safe_limit, safe_offset),
        )
        return [self._task_from_row(row) for row in rows]

    def count_tasks(self, conversation_id: str) -> int:
        row = self._fetch_one(
            """
            SELECT COUNT(*) AS total FROM agent_tasks
            WHERE conversation_id = ?
            """,
            (conversation_id,),
        )
        return int(row["total"]) if row else 0

    def list_task_summaries(
        self,
        *,
        status: TaskStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[TaskListSummaryRecord], int]:
        """Task summaries across conversations, newest first.

        Returns one page plus the total matching the same
        filter, read from one snapshot so the page and total
        can never disagree.  Due pending approvals are lazily
        expired globally before filtering and counting, so a
        task parked in ``awaiting_approval`` whose approval TTL
        has passed is absent from that filter and already
        present under ``failed`` with
        ``TOOL_APPROVAL_EXPIRED`` -- the operator list is often
        the first read after the TTL lapses, with no detail
        read to trigger the scoped sweep first.

        The SELECT names only summary columns: ``input_text``,
        ``output_text``, ``error_message``, and ``steps_json``
        (raw tool arguments and results) are never read, so the
        list cannot leak them (and corruption in those unread
        columns cannot block it; the task detail endpoints
        still fail closed on it).  ``usage_json`` is read, so
        its corruption fails closed like the detail read.
        """
        if status is not None and status not in TASK_STATUSES:
            # Never echo the rejected value: it is caller input
            # and the valid set is fixed and documented.
            raise ValueError("unknown task status")
        self._expire_due_pending_approvals()
        safe_limit = min(max(limit, 1), 200)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        where = "WHERE status = ?" if status is not None else ""
        filter_parameters: tuple[str, ...] = (
            (status,) if status is not None else ()
        )
        with self._lock:
            connection = self._connect()
            # A caller-held transaction already provides the
            # snapshot; only open (and roll back) our own when
            # the connection is idle, mirroring
            # list_approval_summaries.
            own_transaction = not connection.in_transaction
            try:
                if own_transaction:
                    connection.execute("BEGIN")
                rows = connection.execute(
                    f"""
                    SELECT id, conversation_id, request_id, status,
                           error_code, usage_json, model_calls,
                           created_at, updated_at, started_at,
                           finished_at
                    FROM agent_tasks
                    {where}
                    ORDER BY created_at DESC, rowid DESC
                    LIMIT ? OFFSET ?
                    """,
                    (*filter_parameters, safe_limit, safe_offset),
                ).fetchall()
                total = int(
                    connection.execute(
                        "SELECT COUNT(*) AS total "
                        f"FROM agent_tasks {where}",
                        filter_parameters,
                    ).fetchone()["total"]
                )
                return (
                    [
                        self._task_list_summary_from_row(row)
                        for row in rows
                    ],
                    total,
                )
            except sqlite3.Error as exc:
                raise PersistenceError(
                    "database operation failed"
                ) from exc
            finally:
                if own_transaction and connection.in_transaction:
                    connection.rollback()

    def create_approval_for_task(
        self,
        task_id: str,
        conversation_id: str,
        *,
        tool_call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        steps: list[dict[str, Any]],
        usage: dict[str, int],
        model_calls: int,
    ) -> ToolApprovalRecord:
        """Park a task in ``awaiting_approval`` with its approval row.

        The task transition and the approval insert land in one
        immediate transaction, so a concurrent duplicate from
        another process serializes behind the winner.  Repeating
        the same parking — same task, tool call, tool, arguments,
        and conversation — while that approval is still pending or
        executing is an idempotent no-op returning the existing
        approval, mirroring duplicate completion; the loser of a
        concurrent duplicate therefore observes the winner's
        approval instead of a storage failure.  A different tool
        call (or tool/arguments/conversation) for an already
        parked task, and parking a terminal task, still raise
        and write nothing.  The task must belong to
        ``conversation_id`` (checked before any write, including
        the duplicate path, mirroring
        :meth:`complete_task_with_message`): naming another
        conversation — or a nonexistent one — raises and writes
        nothing instead of attaching the approval, and every
        later expiry/finalize timestamp update, to a conversation
        the task never belonged to.
        """
        approval_id = uuid4().hex
        now_datetime = _utcnow()
        now = _as_text(now_datetime)
        expires_at = _as_text(
            now_datetime + timedelta(seconds=self.approval_ttl_seconds)
        )

        def operation(connection: sqlite3.Connection) -> str:
            task_row = connection.execute(
                "SELECT conversation_id, status FROM agent_tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
            if task_row is None:
                raise PersistenceError("task does not exist")
            if task_row["conversation_id"] != conversation_id:
                raise PersistenceError(
                    "task does not belong to the conversation"
                )
            if task_row["status"] == "awaiting_approval":
                existing = connection.execute(
                    """
                    SELECT id, conversation_id, tool_name,
                           arguments_json, status
                    FROM tool_approvals
                    WHERE task_id = ? AND tool_call_id = ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT 1
                    """,
                    (task_id, tool_call_id),
                ).fetchone()
                if (
                    existing is not None
                    and existing["status"] in {"pending", "executing"}
                    and existing["conversation_id"] == conversation_id
                    and existing["tool_name"] == tool_name
                    and _loads_stored_json(
                        existing["arguments_json"],
                        {},
                        expected=dict,
                        column="tool_approvals.arguments_json",
                    )
                    == arguments
                ):
                    return existing["id"]
                raise PersistenceError(
                    "task cannot transition to awaiting_approval"
                )
            if task_row["status"] not in {"pending", "running"}:
                raise PersistenceError(
                    "task cannot transition to awaiting_approval"
                )
            changed = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'awaiting_approval', steps_json = ?, usage_json = ?,
                    model_calls = ?, updated_at = ?
                WHERE id = ? AND status IN ('pending', 'running')
                """,
                (
                    json.dumps(steps, ensure_ascii=False),
                    json.dumps(usage, ensure_ascii=False),
                    model_calls,
                    now,
                    task_id,
                ),
            )
            if changed.rowcount != 1:
                raise PersistenceError(
                    "task cannot transition to awaiting_approval"
                )
            connection.execute(
                """
                INSERT INTO tool_approvals (
                    id, task_id, conversation_id, tool_call_id, tool_name,
                    arguments_json, status, created_at, updated_at, expires_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
                """,
                (
                    approval_id,
                    task_id,
                    conversation_id,
                    tool_call_id,
                    tool_name,
                    json.dumps(arguments, ensure_ascii=False),
                    now,
                    now,
                    expires_at,
                ),
            )
            return approval_id

        resolved_id = self._transaction(operation, immediate=True)
        approval = self.get_approval(resolved_id)
        assert approval is not None
        return approval

    def get_approval(self, approval_id: str) -> ToolApprovalRecord | None:
        # Lazy expiry on read (see _expire_due_pending_approvals).
        self._expire_due_pending_approvals(approval_id=approval_id)
        row = self._fetch_one(
            "SELECT * FROM tool_approvals WHERE id = ?",
            (approval_id,),
        )
        return self._approval_from_row(row) if row else None

    def list_approvals(self, task_id: str) -> list[ToolApprovalRecord]:
        self._expire_due_pending_approvals(task_id=task_id)
        rows = self._fetch_all(
            """
            SELECT * FROM tool_approvals
            WHERE task_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (task_id,),
        )
        return [self._approval_from_row(row) for row in rows]

    def list_conversation_approval_summaries(
        self,
        conversation_id: str,
        *,
        limit: int = 500,
        offset: int = 0,
    ) -> list[ApprovalSummaryRecord]:
        """Approval summaries for export, oldest first.

        The SELECT names only summary columns: ``arguments_json``,
        ``result``, ``error_message``, and ``decided_by`` are never
        read, so export cannot leak approval parameters, tool
        output, or the decision audit principal (and corruption in
        those unread columns cannot block a summary export; the
        approval detail endpoints still fail closed on it).
        """
        self._expire_due_pending_approvals(
            conversation_id=conversation_id
        )
        safe_limit = min(max(limit, 1), 2000)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        rows = self._fetch_all(
            """
            SELECT id, task_id, conversation_id, tool_name, status,
                   error_code, created_at, updated_at, expires_at,
                   decided_at
            FROM tool_approvals
            WHERE conversation_id = ?
            ORDER BY created_at ASC, rowid ASC
            LIMIT ? OFFSET ?
            """,
            (conversation_id, safe_limit, safe_offset),
        )
        return [
            self._approval_summary_from_row(row) for row in rows
        ]

    def count_conversation_approvals(
        self, conversation_id: str
    ) -> int:
        row = self._fetch_one(
            "SELECT COUNT(*) AS total FROM tool_approvals "
            "WHERE conversation_id = ?",
            (conversation_id,),
        )
        return int(row["total"]) if row else 0

    def list_approval_summaries(
        self,
        *,
        status: ApprovalStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[ApprovalListSummaryRecord], int]:
        """Approval summaries across conversations, newest first.

        Returns one page plus the total matching the same filter,
        read from one snapshot so the page and total can never
        disagree.  Due pending approvals are lazily expired
        globally before filtering and counting, so a
        ``status="pending"`` page never lists an approval whose
        TTL has passed and ``status="failed"`` already includes
        it as ``TOOL_APPROVAL_EXPIRED`` -- the operator list is
        often the first read after the TTL lapses, with no detail
        read to trigger the scoped sweep first.

        The SELECT names only summary columns: ``arguments_json``,
        ``result``, and ``error_message`` are never read, so the
        list cannot leak approval parameters or tool output (and
        corruption in those unread columns cannot block it; the
        approval detail endpoints still fail closed on it).
        ``decided_by`` is included: it is a token fingerprint or
        ``"anonymous"``, never a plaintext credential, and the
        list is the audit view the export deliberately is not.
        """
        if status is not None and status not in APPROVAL_STATUSES:
            # Never echo the rejected value: it is caller input
            # and the valid set is fixed and documented.
            raise ValueError("unknown approval status")
        self._expire_due_pending_approvals()
        safe_limit = min(max(limit, 1), 200)
        safe_offset = min(max(offset, 0), MAX_PAGINATION_OFFSET)
        where = "WHERE status = ?" if status is not None else ""
        filter_parameters: tuple[str, ...] = (
            (status,) if status is not None else ()
        )
        with self._lock:
            connection = self._connect()
            # A caller-held transaction already provides the
            # snapshot; only open (and roll back) our own when
            # the connection is idle, mirroring
            # get_conversation_snapshot.
            own_transaction = not connection.in_transaction
            try:
                if own_transaction:
                    connection.execute("BEGIN")
                rows = connection.execute(
                    f"""
                    SELECT id, task_id, conversation_id,
                           tool_call_id, tool_name, status,
                           error_code, created_at, updated_at,
                           expires_at, decided_at, decided_by
                    FROM tool_approvals
                    {where}
                    ORDER BY created_at DESC, rowid DESC
                    LIMIT ? OFFSET ?
                    """,
                    (*filter_parameters, safe_limit, safe_offset),
                ).fetchall()
                total = int(
                    connection.execute(
                        "SELECT COUNT(*) AS total "
                        f"FROM tool_approvals {where}",
                        filter_parameters,
                    ).fetchone()["total"]
                )
                return (
                    [
                        self._approval_list_summary_from_row(row)
                        for row in rows
                    ],
                    total,
                )
            except sqlite3.Error as exc:
                raise PersistenceError(
                    "database operation failed"
                ) from exc
            finally:
                if own_transaction and connection.in_transaction:
                    connection.rollback()

    def get_conversation_snapshot(
        self,
        conversation_id: str,
        *,
        messages_limit: int = 500,
        messages_offset: int = 0,
        tasks_limit: int = 500,
        tasks_offset: int = 0,
        approvals_limit: int | None = None,
        approvals_offset: int = 0,
    ) -> ConversationSnapshot | None:
        """Read metadata, pages, and totals from one snapshot.

        The detail and export endpoints used to assemble their
        payloads from separate calls (conversation, page, count,
        page, count, ...), each in its own transaction.  A write
        landing between them -- a rename, an append, a completion,
        a deletion -- produced a payload describing no state that
        ever existed: totals disagreeing with their page, or a
        partial archive of a just-deleted conversation.  Even
        without concurrency, ``list_tasks`` lazily expired a due
        approval after the metadata was read, so an export showed
        the expired task/approval beside a pre-expiry
        ``conversation.updated_at``.

        Lazy expiry therefore runs first, in its own transaction,
        and every read after it runs inside one deferred read
        transaction under the repository lock.  In WAL mode the
        first SELECT pins a read snapshot: writers in other
        processes commit freely but stay invisible until the
        snapshot ends, so a concurrent deletion yields either the
        complete pre-delete state or (when it commits first)
        ``None`` -- never a mix.  The transaction is read-only and
        always rolled back, persisting nothing.  Approval
        summaries are included only when ``approvals_limit`` is
        given, and that query still never reads the sensitive
        approval columns (see
        :meth:`list_conversation_approval_summaries`).
        """
        self._expire_due_pending_approvals(
            conversation_id=conversation_id
        )

        def clamp_limit(limit: int) -> int:
            return min(max(limit, 1), 2000)

        def clamp_offset(offset: int) -> int:
            return min(max(offset, 0), MAX_PAGINATION_OFFSET)

        with self._lock:
            connection = self._connect()
            # A caller-held transaction already provides the
            # snapshot; only open (and roll back) our own when
            # the connection is idle.
            own_transaction = not connection.in_transaction
            try:
                if own_transaction:
                    connection.execute("BEGIN")
                row = connection.execute(
                    "SELECT * FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()
                if row is None:
                    return None
                conversation = self._conversation_from_row(row)
                message_rows = connection.execute(
                    """
                    SELECT * FROM messages
                    WHERE conversation_id = ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT ? OFFSET ?
                    """,
                    (
                        conversation_id,
                        clamp_limit(messages_limit),
                        clamp_offset(messages_offset),
                    ),
                ).fetchall()
                messages_total = int(
                    connection.execute(
                        "SELECT COUNT(*) AS total FROM messages "
                        "WHERE conversation_id = ?",
                        (conversation_id,),
                    ).fetchone()["total"]
                )
                task_rows = connection.execute(
                    """
                    SELECT * FROM agent_tasks
                    WHERE conversation_id = ?
                    ORDER BY created_at ASC, rowid ASC
                    LIMIT ? OFFSET ?
                    """,
                    (
                        conversation_id,
                        clamp_limit(tasks_limit),
                        clamp_offset(tasks_offset),
                    ),
                ).fetchall()
                tasks_total = int(
                    connection.execute(
                        "SELECT COUNT(*) AS total FROM agent_tasks "
                        "WHERE conversation_id = ?",
                        (conversation_id,),
                    ).fetchone()["total"]
                )
                approval_rows: list[sqlite3.Row] = []
                approvals_total = 0
                if approvals_limit is not None:
                    approval_rows = connection.execute(
                        """
                        SELECT id, task_id, conversation_id,
                               tool_name, status, error_code,
                               created_at, updated_at, expires_at,
                               decided_at
                        FROM tool_approvals
                        WHERE conversation_id = ?
                        ORDER BY created_at ASC, rowid ASC
                        LIMIT ? OFFSET ?
                        """,
                        (
                            conversation_id,
                            clamp_limit(approvals_limit),
                            clamp_offset(approvals_offset),
                        ),
                    ).fetchall()
                    approvals_total = int(
                        connection.execute(
                            "SELECT COUNT(*) AS total "
                            "FROM tool_approvals "
                            "WHERE conversation_id = ?",
                            (conversation_id,),
                        ).fetchone()["total"]
                    )
                return ConversationSnapshot(
                    conversation=conversation,
                    messages=[
                        self._message_from_row(item)
                        for item in message_rows
                    ],
                    messages_total=messages_total,
                    tasks=[
                        self._task_from_row(item)
                        for item in task_rows
                    ],
                    tasks_total=tasks_total,
                    approvals=[
                        self._approval_summary_from_row(item)
                        for item in approval_rows
                    ],
                    approvals_total=approvals_total,
                )
            except sqlite3.Error as exc:
                raise PersistenceError(
                    "database operation failed"
                ) from exc
            finally:
                if own_transaction and connection.in_transaction:
                    connection.rollback()

    @staticmethod
    def _expire_pending_approval(
        connection: sqlite3.Connection,
        approval_id: str,
        now_datetime: datetime,
    ) -> bool:
        """Expire one due pending approval inside the caller's transaction.

        The approval reaches its terminal ``failed`` state with
        ``TOOL_APPROVAL_EXPIRED`` and, when its task is still awaiting
        approval, the task is failed with the same code and the
        conversation timestamp moves — all in the caller's single
        transaction, so an expired approval can never be half-decided
        or execute afterwards.  A pending approval whose task already
        reached another state expires without touching that task.
        Returns whether the approval expired.
        """
        row = connection.execute(
            """
            SELECT task_id, conversation_id, status, expires_at
            FROM tool_approvals
            WHERE id = ?
            """,
            (approval_id,),
        ).fetchone()
        if row is None or row["status"] != "pending":
            return False
        if not row["expires_at"]:
            return False
        try:
            expires_at = datetime.fromisoformat(row["expires_at"])
        except ValueError:
            return False
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at > now_datetime:
            return False
        now = _as_text(now_datetime)
        changed = connection.execute(
            """
            UPDATE tool_approvals
            SET status = 'failed', result = NULL, error_code = ?,
                error_message = ?, updated_at = ?, decided_at = ?
            WHERE id = ? AND status = 'pending'
            """,
            (
                APPROVAL_EXPIRED_ERROR_CODE,
                APPROVAL_EXPIRED_ERROR_MESSAGE,
                now,
                now,
                approval_id,
            ),
        )
        if changed.rowcount != 1:
            # Another process decided or expired the approval first
            # (the read-path expiry sweep runs deferred, so it can
            # lose this race).  That outcome stands; this call did
            # not expire anything and must not misreport a storage
            # failure for a decision that simply already happened.
            # Callers re-read the approval and observe the winner.
            return False
        task_changed = connection.execute(
            """
            UPDATE agent_tasks
            SET status = 'failed', error_code = ?, error_message = ?,
                updated_at = ?, finished_at = ?
            WHERE id = ? AND status = 'awaiting_approval'
            """,
            (
                APPROVAL_EXPIRED_ERROR_CODE,
                APPROVAL_EXPIRED_ERROR_MESSAGE,
                now,
                now,
                row["task_id"],
            ),
        )
        if task_changed.rowcount == 1:
            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
                """,
                (now, row["conversation_id"]),
            )
        return True

    def _expire_due_pending_approvals(
        self,
        *,
        approval_id: str | None = None,
        task_id: str | None = None,
        conversation_id: str | None = None,
    ) -> int:
        """Terminalize due pending approvals in scope, in one transaction.

        Decision attempts and startup reconciliation already expire
        due approvals, but a long-lived process would otherwise keep
        reporting an approval whose TTL passed as ``pending`` (and
        its task as ``awaiting_approval``) until a decision or a
        restart.  Approval/task reads call this first, scoped to what
        they are about to return, so the read observes the terminal
        ``TOOL_APPROVAL_EXPIRED`` state.  Every expiry in the sweep
        lands in the same transaction as the others: a failure rolls
        the whole sweep back instead of half-expiring an approval
        from its task.  Unexpired or already-decided approvals are
        untouched, and repeating the sweep changes nothing.
        """
        now_datetime = _utcnow()
        clauses = ["status = 'pending'", "expires_at IS NOT NULL"]
        parameters: list[str] = []
        if approval_id is not None:
            clauses.append("id = ?")
            parameters.append(approval_id)
        if task_id is not None:
            clauses.append("task_id = ?")
            parameters.append(task_id)
        if conversation_id is not None:
            clauses.append("conversation_id = ?")
            parameters.append(conversation_id)
        statement = (
            "SELECT id FROM tool_approvals WHERE "
            + " AND ".join(clauses)
            + " ORDER BY created_at ASC, rowid ASC"
        )

        def operation(connection: sqlite3.Connection) -> int:
            pending_ids = [
                row["id"]
                for row in connection.execute(
                    statement, tuple(parameters)
                ).fetchall()
            ]
            return sum(
                1
                for pending_id in pending_ids
                if self._expire_pending_approval(
                    connection, pending_id, now_datetime
                )
            )

        return self._transaction(operation)

    def claim_approval(
        self,
        approval_id: str,
        *,
        decided_by: str | None = None,
    ) -> tuple[ToolApprovalRecord | None, bool]:
        """Claim a pending approval for execution, atomically.

        The transaction is immediate (write lock before the first
        read), so against another process deciding the same
        approval — reject, expiry, a competing claim — exactly one
        side wins and the loser re-reads the winner's outcome:
        ``claimed=False`` with the decided approval, never a
        persistence failure for a race that resolved cleanly.

        The claim is the approve decision point, so ``decided_by``
        is recorded here: it survives a crash during execution and
        the interrupted-work reconciliation that follows.  An
        approval that expires instead is system-terminalized and
        keeps ``decided_by`` NULL.
        """
        decided_by = validate_decided_by(decided_by)
        now_datetime = _utcnow()
        now = _as_text(now_datetime)

        def operation(connection: sqlite3.Connection) -> bool:
            # An expired pending approval is terminally failed (with
            # its task) in this same transaction instead of being
            # claimed for execution.
            if self._expire_pending_approval(
                connection, approval_id, now_datetime
            ):
                return False
            row = connection.execute(
                "SELECT status FROM tool_approvals WHERE id = ?",
                (approval_id,),
            ).fetchone()
            if row is None or row["status"] != "pending":
                return False
            changed = connection.execute(
                """
                UPDATE tool_approvals
                SET status = 'executing', updated_at = ?,
                    decided_by = COALESCE(decided_by, ?)
                WHERE id = ? AND status = 'pending'
                  AND EXISTS (
                      SELECT 1
                      FROM agent_tasks
                      WHERE agent_tasks.id = tool_approvals.task_id
                        AND agent_tasks.status = 'awaiting_approval'
                  )
                """,
                (now, decided_by, approval_id),
            )
            return changed.rowcount == 1

        claimed = self._transaction(operation, immediate=True)
        return self.get_approval(approval_id), claimed

    def fail_stale_approval(
        self,
        approval_id: str,
        *,
        error_code: str,
        error_message: str,
        decided_by: str | None = None,
    ) -> ToolApprovalRecord | None:
        decided_by = validate_decided_by(decided_by)
        now = _as_text(_utcnow())
        self._execute(
            """
            UPDATE tool_approvals
            SET status = 'failed', error_code = ?, error_message = ?,
                updated_at = ?, decided_at = ?,
                decided_by = COALESCE(decided_by, ?)
            WHERE id = ? AND status = 'pending'
              AND NOT EXISTS (
                  SELECT 1
                  FROM agent_tasks
                  WHERE agent_tasks.id = tool_approvals.task_id
                    AND agent_tasks.status = 'awaiting_approval'
              )
            """,
            (
                error_code,
                error_message,
                now,
                now,
                decided_by,
                approval_id,
            ),
        )
        return self.get_approval(approval_id)

    def finish_approval(
        self,
        approval_id: str,
        *,
        status: str,
        result: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        decided_by: str | None = None,
    ) -> ToolApprovalRecord | None:
        if status not in {"approved", "failed"}:
            raise ValueError("approval can only finish as approved or failed")
        decided_by = validate_decided_by(decided_by)
        now = _as_text(_utcnow())
        self._execute(
            """
            UPDATE tool_approvals
            SET status = ?, result = ?, error_code = ?, error_message = ?,
                updated_at = ?, decided_at = ?,
                decided_by = COALESCE(decided_by, ?)
            WHERE id = ? AND status = 'executing'
            """,
            (
                status,
                result,
                error_code,
                error_message,
                now,
                now,
                decided_by,
                approval_id,
            ),
        )
        return self.get_approval(approval_id)

    @staticmethod
    def _finalize_approval_task_in_transaction(
        connection: sqlite3.Connection,
        approval_id: str,
        now: str,
        duration_ms: float | None,
        max_argument_chars: int,
    ) -> tuple[str, bool] | None:
        """Apply a decided approval to its task inside the caller's
        transaction; see :meth:`finalize_approval_task`."""
        row = connection.execute(
            """
            SELECT tool_approvals.task_id,
                   tool_approvals.conversation_id,
                   tool_approvals.tool_call_id,
                   tool_approvals.tool_name,
                   tool_approvals.arguments_json,
                   tool_approvals.status AS approval_status,
                   tool_approvals.result,
                   tool_approvals.error_code,
                   tool_approvals.error_message,
                   agent_tasks.status AS task_status,
                   agent_tasks.steps_json
            FROM tool_approvals
            LEFT JOIN agent_tasks
              ON agent_tasks.id = tool_approvals.task_id
            WHERE tool_approvals.id = ?
            """,
            (approval_id,),
        ).fetchone()
        if row is None:
            return None
        task_id = row["task_id"]
        if row["approval_status"] not in {"approved", "failed"}:
            return task_id, False
        if row["task_status"] != "awaiting_approval":
            return task_id, False

        if row["approval_status"] == "approved":
            # Corrupt stored JSON fails the whole transaction closed:
            # the task stays awaiting approval and no message is
            # inserted, rather than rewriting history from a
            # wrong-shaped steps value.
            steps = _loads_stored_json(
                row["steps_json"],
                [],
                expected=list,
                column="agent_tasks.steps_json",
            )
            if not all(isinstance(step, dict) for step in steps):
                raise PersistenceError(
                    "stored agent_tasks.steps_json is corrupt"
                )
            steps = [
                *steps,
                {
                    "step": len(steps) + 1,
                    "tool_call_id": row["tool_call_id"],
                    "tool": row["tool_name"],
                    # The approval record keeps the complete
                    # arguments that executed; the step copy is
                    # summarized when oversized (legacy rows).
                    "arguments": _summarize_recorded_arguments(
                        _loads_stored_json(
                            row["arguments_json"],
                            {},
                            expected=dict,
                            column="tool_approvals.arguments_json",
                        ),
                        max_argument_chars,
                    ),
                    "status": "completed",
                    "result": row["result"],
                    "error_code": None,
                    "error_message": None,
                    "duration_ms": duration_ms or 0,
                },
            ]
            connection.execute(
                """
                INSERT INTO messages (
                    id, conversation_id, role, content, created_at
                )
                VALUES (?, ?, 'assistant', ?, ?)
                """,
                (
                    uuid4().hex,
                    row["conversation_id"],
                    row["result"] or "",
                    now,
                ),
            )
            changed = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'completed', output_text = ?,
                    error_code = NULL, error_message = NULL,
                    steps_json = ?, updated_at = ?, finished_at = ?
                WHERE id = ? AND status = 'awaiting_approval'
                """,
                (
                    row["result"] or "",
                    json.dumps(steps, ensure_ascii=False),
                    now,
                    now,
                    task_id,
                ),
            )
        else:
            changed = connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'failed', error_code = ?,
                    error_message = ?, updated_at = ?,
                    finished_at = ?
                WHERE id = ? AND status = 'awaiting_approval'
                """,
                (
                    row["error_code"] or "TOOL_EXECUTION_FAILED",
                    row["error_message"] or "approved tool failed",
                    now,
                    now,
                    task_id,
                ),
            )
        if changed.rowcount != 1:
            raise PersistenceError(
                "approval finalization lost a concurrent update"
            )
        connection.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (now, row["conversation_id"]),
        )
        return task_id, True

    def finalize_approval_task(
        self,
        approval_id: str,
        *,
        duration_ms: float | None = None,
        max_argument_chars: int = 20_000,
    ) -> tuple[ToolApprovalRecord | None, AgentTaskRecord | None, bool]:
        """Apply a decided approval to its task in one transaction.

        For an approved approval this inserts the assistant message,
        completes the task, and updates the conversation timestamp
        atomically; for a failed approval it fails the task with the
        recorded error.  It is a no-op unless the approval is
        ``approved``/``failed`` and the task is still
        ``awaiting_approval``, so retrying approve after a persistence
        failure reconciles the task without re-executing the tool, and
        repeating it after finalization changes nothing.  The
        transaction is immediate so duplicate finalizations from
        two processes serialize: the loser observes the completed
        task and returns ``changed=False`` instead of inserting a
        second message or failing on a lost concurrent update.
        """
        now = _as_text(_utcnow())
        resolved = self._transaction(
            lambda connection: self._finalize_approval_task_in_transaction(
                connection,
                approval_id,
                now,
                duration_ms,
                max_argument_chars,
            ),
            immediate=True,
        )
        if resolved is None:
            return None, None, False
        task_id, changed = resolved
        return (
            self.get_approval(approval_id),
            self.get_task(task_id),
            changed,
        )

    def finish_approval_and_finalize(
        self,
        approval_id: str,
        *,
        status: str,
        result: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        duration_ms: float | None = None,
        max_argument_chars: int = 20_000,
        decided_by: str | None = None,
    ) -> tuple[ToolApprovalRecord | None, AgentTaskRecord | None, bool]:
        """Finish an executing approval and finalize its task atomically.

        The approval decision, the assistant message (on success),
        the task transition, and the conversation timestamp land in
        one transaction, so a crash cannot split the decision from
        its task outcome.  If the approval is no longer ``executing``
        this degrades to :meth:`finalize_approval_task` semantics:
        a decided approval is applied to a still-awaiting task and
        anything else is a no-op.  Immediate, like the other
        decision transactions, so a racing reject or duplicate
        finalize in another process serializes instead of losing
        a guarded update and misreporting a storage failure.
        """
        if status not in {"approved", "failed"}:
            raise ValueError("approval can only finish as approved or failed")
        decided_by = validate_decided_by(decided_by)
        now = _as_text(_utcnow())

        def operation(
            connection: sqlite3.Connection,
        ) -> tuple[str, bool] | None:
            connection.execute(
                """
                UPDATE tool_approvals
                SET status = ?, result = ?, error_code = ?,
                    error_message = ?, updated_at = ?, decided_at = ?,
                    decided_by = COALESCE(decided_by, ?)
                WHERE id = ? AND status = 'executing'
                """,
                (
                    status,
                    result,
                    error_code,
                    error_message,
                    now,
                    now,
                    decided_by,
                    approval_id,
                ),
            )
            return self._finalize_approval_task_in_transaction(
                connection,
                approval_id,
                now,
                duration_ms,
                max_argument_chars,
            )

        resolved = self._transaction(operation, immediate=True)
        if resolved is None:
            return None, None, False
        task_id, changed = resolved
        return (
            self.get_approval(approval_id),
            self.get_task(task_id),
            changed,
        )

    def repair_executing_approval_from_operation(
        self,
        approval_id: str,
        *,
        max_argument_chars: int = 20_000,
    ) -> tuple[ToolApprovalRecord | None, AgentTaskRecord | None, bool]:
        """Repair an executing approval from its recorded operation.

        The idempotency record is finished before the approval, so a
        crash in between leaves an ``executing`` approval whose
        linked operation is already terminal.  That recorded outcome
        is authoritative: a completed operation approves the approval
        with its result and completes the task (assistant message
        inserted once), a failed operation fails both with the
        recorded error — all in one transaction and without
        re-executing the tool.  An approval that is not executing,
        has no linked operation, or whose operation is still
        ``in_progress`` is left untouched for the interrupted-work
        semantics.  Returns ``(approval, task, changed)``.
        """
        now = _as_text(_utcnow())

        def operation(
            connection: sqlite3.Connection,
        ) -> tuple[str, bool] | None:
            row = connection.execute(
                """
                SELECT tool_approvals.task_id,
                       tool_approvals.status AS approval_status,
                       tool_idempotency.status AS operation_status,
                       tool_idempotency.result AS operation_result,
                       tool_idempotency.error_code AS operation_error_code,
                       tool_idempotency.error_message
                           AS operation_error_message
                FROM tool_approvals
                LEFT JOIN tool_idempotency
                  ON tool_idempotency.operation_key
                     = tool_approvals.operation_key
                WHERE tool_approvals.id = ?
                """,
                (approval_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = row["task_id"]
            if row["approval_status"] != "executing":
                return task_id, False
            if row["operation_status"] not in {"completed", "failed"}:
                return task_id, False
            if row["operation_status"] == "completed":
                status = "approved"
                result = row["operation_result"]
                error_code = None
                error_message = None
            else:
                status = "failed"
                result = None
                error_code = (
                    row["operation_error_code"] or "TOOL_EXECUTION_FAILED"
                )
                error_message = (
                    row["operation_error_message"]
                    or "side effect previously failed"
                )
            changed = connection.execute(
                """
                UPDATE tool_approvals
                SET status = ?, result = ?, error_code = ?,
                    error_message = ?, updated_at = ?, decided_at = ?
                WHERE id = ? AND status = 'executing'
                """,
                (
                    status,
                    result,
                    error_code,
                    error_message,
                    now,
                    now,
                    approval_id,
                ),
            )
            if changed.rowcount != 1:
                raise PersistenceError(
                    "approval repair lost a concurrent update"
                )
            resolved = self._finalize_approval_task_in_transaction(
                connection,
                approval_id,
                now,
                None,
                max_argument_chars,
            )
            assert resolved is not None
            return resolved[0], True

        resolved = self._transaction(operation, immediate=True)
        if resolved is None:
            return None, None, False
        task_id, changed = resolved
        return (
            self.get_approval(approval_id),
            self.get_task(task_id),
            changed,
        )

    def cancel_approval_execution(
        self,
        approval_id: str,
        *,
        operation_key: str | None = None,
        error_code: str,
        error_message: str,
        operation_error_code: str | None = None,
        operation_error_message: str | None = None,
    ) -> None:
        """Fail an executing approval, its task, and its operation claim.

        The operation claim may carry a different error than the
        approval/task: cancellation is a known request outcome, while
        a claimed side effect may still land afterwards, which the
        caller records as an unknown outcome.  Immediate so it
        serializes with a racing finish/repair in another process:
        exactly one of them transitions the executing approval.
        """
        now = _as_text(_utcnow())

        def operation(connection: sqlite3.Connection) -> None:
            approval_row = connection.execute(
                """
                SELECT task_id, conversation_id
                FROM tool_approvals
                WHERE id = ?
                """,
                (approval_id,),
            ).fetchone()
            if approval_row is None:
                return

            changed = connection.execute(
                """
                UPDATE tool_approvals
                SET status = 'failed', result = NULL, error_code = ?,
                    error_message = ?, updated_at = ?, decided_at = ?
                WHERE id = ? AND status = 'executing'
                """,
                (
                    error_code,
                    error_message,
                    now,
                    now,
                    approval_id,
                ),
            )
            if changed.rowcount == 1:
                task_changed = connection.execute(
                    """
                    UPDATE agent_tasks
                    SET status = 'failed', error_code = ?, error_message = ?,
                        updated_at = ?, finished_at = ?
                    WHERE id = ? AND status = 'awaiting_approval'
                    """,
                    (
                        error_code,
                        error_message,
                        now,
                        now,
                        approval_row["task_id"],
                    ),
                )
                if task_changed.rowcount == 1:
                    connection.execute(
                        """
                        UPDATE conversations
                        SET updated_at = ?
                        WHERE id = ?
                        """,
                        (now, approval_row["conversation_id"]),
                    )

            if operation_key is not None:
                connection.execute(
                    """
                    UPDATE tool_idempotency
                    SET status = 'failed', result = NULL, error_code = ?,
                        error_message = ?, updated_at = ?
                    WHERE operation_key = ? AND status = 'in_progress'
                    """,
                    (
                        operation_error_code or error_code,
                        operation_error_message or error_message,
                        now,
                        operation_key,
                    ),
                )

        self._transaction(operation, immediate=True)

    def reject_approval(
        self,
        approval_id: str,
        *,
        error_code: str = "TOOL_APPROVAL_REJECTED",
        error_message: str = "User rejected the pending tool action",
        stale_error_code: str = "TOOL_APPROVAL_STALE",
        stale_error_message: str = "task is no longer awaiting approval",
        decided_by: str | None = None,
    ) -> tuple[ToolApprovalRecord | None, AgentTaskRecord | None, bool]:
        """Resolve a pending approval rejection in one transaction.

        An approval whose task is still awaiting approval is rejected and
        its task is failed with ``error_code``; the conversation timestamp
        is updated in the same transaction.  A pending approval whose task
        has already reached another state is stale: it is failed with
        ``stale_error_code`` and the task is left untouched.  An expired
        pending approval is terminally failed with
        ``TOOL_APPROVAL_EXPIRED`` (and its awaiting task with it)
        instead of being rejected.  Already decided approvals are
        returned unchanged, so repeated or racing decisions are
        idempotent.  The transaction is immediate: the write lock
        is taken before the first read, so a racing approve claim
        in another process either commits first (this reject then
        observes ``executing``/decided and returns it unchanged)
        or waits and then observes the rejection.  Losing the race
        is a decision outcome, never a persistence failure.
        ``decided_by`` is recorded on the rejection (and on the
        stale failure a reject attempt causes); an approval that
        expires instead keeps it NULL, as expiry is not a decision.
        """
        decided_by = validate_decided_by(decided_by)
        now_datetime = _utcnow()
        now = _as_text(now_datetime)

        def operation(connection: sqlite3.Connection) -> tuple[str, bool] | None:
            row = connection.execute(
                """
                SELECT tool_approvals.task_id,
                       tool_approvals.conversation_id,
                       tool_approvals.status AS approval_status,
                       agent_tasks.status AS task_status
                FROM tool_approvals
                LEFT JOIN agent_tasks
                  ON agent_tasks.id = tool_approvals.task_id
                WHERE tool_approvals.id = ?
                """,
                (approval_id,),
            ).fetchone()
            if row is None:
                return None
            task_id = row["task_id"]
            if row["approval_status"] != "pending":
                return task_id, False
            if self._expire_pending_approval(
                connection, approval_id, now_datetime
            ):
                return task_id, True

            if row["task_status"] == "awaiting_approval":
                changed = connection.execute(
                    """
                    UPDATE tool_approvals
                    SET status = 'rejected', error_code = NULL,
                        error_message = NULL, updated_at = ?,
                        decided_at = ?,
                        decided_by = COALESCE(decided_by, ?)
                    WHERE id = ? AND status = 'pending'
                      AND EXISTS (
                          SELECT 1
                          FROM agent_tasks
                          WHERE agent_tasks.id = tool_approvals.task_id
                            AND agent_tasks.status = 'awaiting_approval'
                      )
                    """,
                    (now, now, decided_by, approval_id),
                )
                if changed.rowcount != 1:
                    raise PersistenceError(
                        "approval rejection lost a concurrent update"
                    )
                task_changed = connection.execute(
                    """
                    UPDATE agent_tasks
                    SET status = 'failed', error_code = ?,
                        error_message = ?, updated_at = ?,
                        finished_at = ?
                    WHERE id = ? AND status = 'awaiting_approval'
                    """,
                    (error_code, error_message, now, now, task_id),
                )
                if task_changed.rowcount != 1:
                    raise PersistenceError(
                        "approval rejection lost a concurrent update"
                    )
                connection.execute(
                    """
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE id = ?
                    """,
                    (now, row["conversation_id"]),
                )
                return task_id, True

            changed = connection.execute(
                """
                UPDATE tool_approvals
                SET status = 'failed', error_code = ?,
                    error_message = ?, updated_at = ?, decided_at = ?,
                    decided_by = COALESCE(decided_by, ?)
                WHERE id = ? AND status = 'pending'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM agent_tasks
                      WHERE agent_tasks.id = tool_approvals.task_id
                        AND agent_tasks.status = 'awaiting_approval'
                  )
                """,
                (
                    stale_error_code,
                    stale_error_message,
                    now,
                    now,
                    decided_by,
                    approval_id,
                ),
            )
            if changed.rowcount != 1:
                raise PersistenceError(
                    "approval rejection lost a concurrent update"
                )
            return task_id, True

        resolved = self._transaction(operation, immediate=True)
        if resolved is None:
            return None, None, False
        task_id, changed = resolved
        return (
            self.get_approval(approval_id),
            self.get_task(task_id),
            changed,
        )

    def get_tool_operation(
        self,
        operation_key: str,
    ) -> ToolIdempotencyRecord | None:
        row = self._fetch_one(
            "SELECT * FROM tool_idempotency WHERE operation_key = ?",
            (operation_key,),
        )
        return self._tool_operation_from_row(row) if row else None

    def claim_tool_operation(
        self,
        operation_key: str,
        tool_name: str,
        arguments_json: str,
        *,
        approval_id: str | None = None,
    ) -> tuple[ToolIdempotencyRecord, bool]:
        """Claim an idempotency operation, optionally linking an approval.

        The link is written in the same transaction as the claim —
        including when the operation already exists and this approval
        is replaying its recorded outcome — so an executing approval
        always knows which operation record is authoritative for it
        if the process dies before the approval itself is finished.
        """
        now = _as_text(_utcnow())

        def operation(connection: sqlite3.Connection) -> bool:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO tool_idempotency (
                    operation_key, tool_name, arguments_json, status,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, 'in_progress', ?, ?)
                """,
                (operation_key, tool_name, arguments_json, now, now),
            )
            if approval_id is not None:
                connection.execute(
                    """
                    UPDATE tool_approvals
                    SET operation_key = ?, updated_at = ?
                    WHERE id = ? AND status = 'executing'
                    """,
                    (operation_key, now, approval_id),
                )
            return cursor.rowcount == 1

        claimed = self._transaction(operation)
        record = self.get_tool_operation(operation_key)
        assert record is not None
        return record, claimed

    def finish_tool_operation(
        self,
        operation_key: str,
        *,
        status: str,
        result: str | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> ToolIdempotencyRecord | None:
        if status not in {"completed", "failed"}:
            raise ValueError("tool operation can only finish as completed or failed")
        now = _as_text(_utcnow())
        self._execute(
            """
            UPDATE tool_idempotency
            SET status = ?, result = ?, error_code = ?, error_message = ?,
                updated_at = ?
            WHERE operation_key = ? AND status = 'in_progress'
            """,
            (
                status,
                result,
                error_code,
                error_message,
                now,
                operation_key,
            ),
        )
        return self.get_tool_operation(operation_key)

    def _prune_expired_tool_operations(
        self,
        connection: sqlite3.Connection,
        now_datetime: datetime,
    ) -> int:
        """Delete over-age terminal idempotency records in-transaction.

        Only ``completed``/``failed`` records whose terminal
        timestamp (``updated_at``, written when the record reached
        its terminal state) is older than the configured retention
        are deleted.  ``in_progress`` records are never pruned: at
        startup they are first failed as interrupted with a fresh
        timestamp, which starts their retention clock.  A record
        still linked from an ``executing`` approval is also kept,
        because its recorded outcome is what crash repair reads.
        Safety boundary: retention is the deduplication window —
        once a record is pruned, a later identical side-effect
        approval (same tool, same canonical arguments) is no longer
        recognized as a replay and executes again.
        """
        cutoff = _as_text(
            now_datetime
            - timedelta(seconds=self.idempotency_retention_seconds)
        )
        return connection.execute(
            """
            DELETE FROM tool_idempotency
            WHERE status IN ('completed', 'failed')
              AND updated_at < ?
              AND NOT EXISTS (
                  SELECT 1 FROM tool_approvals
                  WHERE tool_approvals.operation_key
                        = tool_idempotency.operation_key
                    AND tool_approvals.status = 'executing'
              )
            """,
            (cutoff,),
        ).rowcount

    def reconcile_interrupted_work(self) -> dict[str, int]:
        """Fail work a previous process left in an intermediate state.

        Call once at startup, before serving requests.  The deployment
        is single-process (one repository owns the SQLite database), so
        at startup nothing from a previous process can still be
        running: ``pending``/``running`` tasks, ``executing``
        approvals, and ``in_progress`` tool operations are all
        interrupted work whose outcome is unknown.  They are marked
        ``failed`` with an interrupted error code and are never
        re-executed, preserving at-most-once side effects; a later
        identical side-effect approval replays the recorded failure
        instead of being blocked as in progress forever.  The one
        exception is an ``executing`` approval whose linked
        idempotency operation is already terminal: the recorded
        operation outcome is known, so the approval is repaired from
        it (completed completes the task, failed fails it with the
        recorded error) instead of being misjudged as interrupted.
        Decided (``approved``/``failed``) approvals whose tasks are
        still ``awaiting_approval`` are finalized from the recorded
        result/error, again without re-executing the tool.  A
        ``pending`` approval awaiting a human decision is legitimate
        waiting state and is left untouched while it is inside its
        TTL; one whose ``expires_at`` has passed is swept to its
        terminal ``TOOL_APPROVAL_EXPIRED`` failure together with its
        awaiting task, in the same transaction.  Finally, terminal
        idempotency records older than the configured retention
        (default 30 days) are pruned in the same transaction and
        counted as ``operations_pruned``; ``in_progress`` records and
        records linked from an ``executing`` approval are never
        pruned.  Retention is the deduplication window: after a
        record is pruned, an identical side-effect approval executes
        again instead of replaying the recorded outcome, so the
        retention must stay above the operator's retry horizon.
        Reconciliation is idempotent: a second call changes nothing.
        """
        now_datetime = _utcnow()
        now = _as_text(now_datetime)

        def operation(connection: sqlite3.Connection) -> dict[str, int]:
            counts = {
                "tasks_failed": 0,
                "approvals_failed": 0,
                "operations_failed": 0,
                "approvals_expired": 0,
                "operations_pruned": 0,
            }
            pending_ids = [
                row["id"]
                for row in connection.execute(
                    """
                    SELECT id FROM tool_approvals
                    WHERE status = 'pending' AND expires_at IS NOT NULL
                    ORDER BY created_at ASC, rowid ASC
                    """
                ).fetchall()
            ]
            for pending_id in pending_ids:
                if self._expire_pending_approval(
                    connection, pending_id, now_datetime
                ):
                    counts["approvals_expired"] += 1
            counts["operations_failed"] = connection.execute(
                """
                UPDATE tool_idempotency
                SET status = 'failed', result = NULL,
                    error_code = 'TOOL_OPERATION_INTERRUPTED',
                    error_message = 'process restarted while the side '
                        || 'effect was in progress; outcome unknown and '
                        || 'not retried',
                    updated_at = ?
                WHERE status = 'in_progress'
                """,
                (now,),
            ).rowcount
            counts["tasks_failed"] += connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'failed',
                    error_code = 'TOOL_APPROVAL_INTERRUPTED',
                    error_message = 'process restarted while the '
                        || 'approved tool was executing; outcome '
                        || 'unknown and not retried',
                    updated_at = ?, finished_at = ?
                WHERE status = 'awaiting_approval'
                  AND EXISTS (
                      SELECT 1 FROM tool_approvals
                      WHERE tool_approvals.task_id = agent_tasks.id
                        AND tool_approvals.status = 'executing'
                  )
                """,
                (now, now),
            ).rowcount
            counts["approvals_failed"] = connection.execute(
                """
                UPDATE tool_approvals
                SET status = 'failed', result = NULL,
                    error_code = 'TOOL_APPROVAL_INTERRUPTED',
                    error_message = 'process restarted while the '
                        || 'approved tool was executing; outcome '
                        || 'unknown and not retried',
                    updated_at = ?, decided_at = ?
                WHERE status = 'executing'
                """,
                (now, now),
            ).rowcount
            counts["tasks_failed"] += connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'failed', error_code = 'TASK_INTERRUPTED',
                    error_message = 'process restarted before the '
                        || 'task finished',
                    updated_at = ?, finished_at = ?
                WHERE status IN ('pending', 'running')
                   OR (
                       status = 'awaiting_approval'
                       AND NOT EXISTS (
                           SELECT 1 FROM tool_approvals
                           WHERE tool_approvals.task_id = agent_tasks.id
                       )
                   )
                """,
                (now, now),
            ).rowcount
            counts["tasks_failed"] += connection.execute(
                """
                UPDATE agent_tasks
                SET status = 'failed',
                    error_code = 'TOOL_APPROVAL_REJECTED',
                    error_message = 'User rejected the pending tool '
                        || 'action',
                    updated_at = ?, finished_at = ?
                WHERE status = 'awaiting_approval'
                  AND EXISTS (
                      SELECT 1 FROM tool_approvals
                      WHERE tool_approvals.task_id = agent_tasks.id
                        AND tool_approvals.status = 'rejected'
                  )
                  AND NOT EXISTS (
                      SELECT 1 FROM tool_approvals
                      WHERE tool_approvals.task_id = agent_tasks.id
                        AND tool_approvals.status IN (
                            'pending', 'executing', 'approved', 'failed'
                        )
                  )
                """,
                (now, now),
            ).rowcount
            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id IN (
                    SELECT conversation_id FROM agent_tasks
                    WHERE status = 'failed' AND finished_at = ?
                )
                """,
                (now, now),
            )
            # Prune last, inside the same transaction: interrupted
            # in_progress records were just failed with a fresh
            # timestamp above, so they cannot be pruned by this same
            # sweep, and executing approvals were already repaired
            # from their terminal records before this transaction.
            counts["operations_pruned"] = (
                self._prune_expired_tool_operations(
                    connection, now_datetime
                )
            )
            return counts

        # Repair executing approvals with a terminal linked operation
        # first: their outcome is recorded, so the interrupted sweep
        # below must not fail them as unknown.
        repairable_ids = [
            row["approval_id"]
            for row in self._fetch_all(
                """
                SELECT tool_approvals.id AS approval_id
                FROM tool_approvals
                JOIN tool_idempotency
                  ON tool_idempotency.operation_key
                     = tool_approvals.operation_key
                WHERE tool_approvals.status = 'executing'
                  AND tool_idempotency.status IN ('completed', 'failed')
                ORDER BY tool_approvals.created_at ASC,
                         tool_approvals.rowid ASC
                """
            )
        ]
        repaired = 0
        for approval_id in repairable_ids:
            _approval, _task, changed = (
                self.repair_executing_approval_from_operation(approval_id)
            )
            repaired += 1 if changed else 0
        counts = self._transaction(operation)
        rows = self._fetch_all(
            """
            SELECT tool_approvals.id AS approval_id
            FROM tool_approvals
            JOIN agent_tasks ON agent_tasks.id = tool_approvals.task_id
            WHERE tool_approvals.status IN ('approved', 'failed')
              AND agent_tasks.status = 'awaiting_approval'
            ORDER BY tool_approvals.created_at ASC, tool_approvals.rowid ASC
            """
        )
        finalized = repaired
        for row in rows:
            _approval, _task, changed = self.finalize_approval_task(
                row["approval_id"]
            )
            finalized += 1 if changed else 0
        counts["approvals_finalized"] = finalized
        return counts

    def prune_terminal_history(
        self,
        retention_days: int,
        *,
        dry_run: bool = False,
        now: datetime | None = None,
    ) -> dict[str, int]:
        """Delete terminal history older than ``retention_days``.

        This is the opt-in bound on long-term growth of tasks,
        approvals, and messages; nothing calls it unless an
        operator configured ``AGENT_RETENTION_DAYS`` or ran the
        ``prune`` CLI with an explicit ``--days``.  A row is
        prunable only when its terminal timestamp is strictly
        older than ``now - retention_days``:

        - terminal (``completed``/``failed``) tasks, by
          ``finished_at`` (falling back to ``updated_at`` for
          legacy rows), together with all of their approvals;
        - terminal (``approved``/``rejected``/``failed``)
          approvals by ``updated_at``, but only when their task
          is also terminal or already gone — an approval whose
          task is still ``awaiting_approval`` carries the
          recorded outcome finalization reads, so it is kept
          however old it is;
        - messages by ``created_at``, but only in conversations
          with no active task and no ``pending``/``executing``
          approval, so a live turn never loses history from
          under itself.

        Safety boundaries: ``pending``/``running``/
        ``awaiting_approval`` tasks and ``pending``/``executing``
        approvals are never deleted, and a terminal task that
        still carries such an approval is kept whole (deleting
        the task would have to cascade into the live approval).
        Conversation rows are always retained — pruning empties
        old history, it does not remove the conversation — and
        tool idempotency records are never touched here; they
        keep their own deduplication-window retention (see
        ``_prune_expired_tool_operations``).  Rows whose
        timestamp is unparseable, naive, or in the future are
        kept (see ``_is_older_than``).

        Selection parses timestamps in Python rather than
        comparing ISO text in SQL, so offsets and malformed
        values are judged exactly; at this starter's scale the
        candidate scan is a few id/timestamp columns.  A real
        run selects and deletes in one immediate transaction,
        so it is atomic against other processes (the CLI is
        safe while the service runs) and a failure midway rolls
        every delete back.  ``dry_run`` runs the identical
        selection in a read snapshot and deletes nothing, so
        its counts are exactly what a real run at that moment
        would delete.  Returns per-table counts keyed
        ``approvals``/``tasks``/``messages`` (deletion order).
        Deletion is irreversible; take a backup first if the
        history might still be needed.
        """
        days = validate_retention_days(retention_days)
        now_datetime = _utcnow() if now is None else now
        if now_datetime.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        cutoff = now_datetime - timedelta(days=days)

        def operation(connection: sqlite3.Connection) -> dict[str, int]:
            active_approval_task_ids = {
                row["task_id"]
                for row in connection.execute(
                    """
                    SELECT DISTINCT task_id FROM tool_approvals
                    WHERE status IN ('pending', 'executing')
                    """
                ).fetchall()
            }
            task_ids = [
                row["id"]
                for row in connection.execute(
                    """
                    SELECT id, finished_at, updated_at
                    FROM agent_tasks
                    WHERE status IN ('completed', 'failed')
                    """
                ).fetchall()
                if row["id"] not in active_approval_task_ids
                and _is_older_than(
                    row["finished_at"] or row["updated_at"], cutoff
                )
            ]
            prunable_task_ids = set(task_ids)
            approval_ids = [
                row["id"]
                for row in connection.execute(
                    """
                    SELECT tool_approvals.id AS id,
                           tool_approvals.task_id AS task_id,
                           tool_approvals.updated_at AS updated_at,
                           agent_tasks.status AS task_status
                    FROM tool_approvals
                    LEFT JOIN agent_tasks
                      ON agent_tasks.id = tool_approvals.task_id
                    WHERE tool_approvals.status IN (
                        'approved', 'rejected', 'failed'
                    )
                    """
                ).fetchall()
                if row["task_id"] in prunable_task_ids
                or (
                    row["task_status"]
                    in (None, "completed", "failed")
                    and _is_older_than(row["updated_at"], cutoff)
                )
            ]
            message_ids = [
                row["id"]
                for row in connection.execute(
                    """
                    SELECT messages.id AS id,
                           messages.created_at AS created_at
                    FROM messages
                    WHERE NOT EXISTS (
                        SELECT 1 FROM agent_tasks
                        WHERE agent_tasks.conversation_id
                              = messages.conversation_id
                          AND agent_tasks.status IN (
                              'pending', 'running',
                              'awaiting_approval'
                          )
                    )
                    AND NOT EXISTS (
                        SELECT 1 FROM tool_approvals
                        WHERE tool_approvals.conversation_id
                              = messages.conversation_id
                          AND tool_approvals.status IN (
                              'pending', 'executing'
                          )
                    )
                    """
                ).fetchall()
                if _is_older_than(row["created_at"], cutoff)
            ]
            counts = {
                "approvals": len(approval_ids),
                "tasks": len(task_ids),
                "messages": len(message_ids),
            }
            if dry_run:
                return counts
            # Approvals before tasks (foreign key), chunked so
            # the IN list stays far below SQLite's bound-variable
            # limit however much history is being pruned.
            for table, ids in (
                ("tool_approvals", approval_ids),
                ("agent_tasks", task_ids),
                ("messages", message_ids),
            ):
                deleted = 0
                for start in range(0, len(ids), 500):
                    chunk = ids[start : start + 500]
                    placeholders = ", ".join("?" for _ in chunk)
                    deleted += connection.execute(
                        f"DELETE FROM {table} "
                        f"WHERE id IN ({placeholders})",
                        tuple(chunk),
                    ).rowcount
                if deleted != len(ids):
                    # The immediate transaction excludes other
                    # writers, so a short delete means the
                    # selection and the delete disagree; roll
                    # everything back rather than report counts
                    # that did not happen.
                    raise PersistenceError(
                        "retention prune deleted an unexpected "
                        "number of rows"
                    )
            return counts

        return self._transaction(operation, immediate=not dry_run)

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
    def _usage_from_raw(raw: Any) -> dict[str, int]:
        usage = _loads_stored_json(
            raw,
            {},
            expected=dict,
            column="agent_tasks.usage_json",
        )
        # Usage is written as plain ints; bool/float/str values are
        # corruption even where pydantic would silently coerce them.
        if not all(
            isinstance(value, int) and not isinstance(value, bool)
            for value in usage.values()
        ):
            raise PersistenceError(
                "stored agent_tasks.usage_json is corrupt"
            )
        return usage

    @staticmethod
    def _task_from_row(row: sqlite3.Row) -> AgentTaskRecord:
        steps = _loads_stored_json(
            row["steps_json"],
            [],
            expected=list,
            column="agent_tasks.steps_json",
        )
        if not all(isinstance(step, dict) for step in steps):
            raise PersistenceError(
                "stored agent_tasks.steps_json is corrupt"
            )
        usage = SQLiteRepository._usage_from_raw(row["usage_json"])
        try:
            return AgentTaskRecord(
                id=row["id"],
                conversation_id=row["conversation_id"],
                request_id=row["request_id"],
                status=row["status"],
                input_text=row["input_text"],
                output_text=row["output_text"],
                error_code=row["error_code"],
                error_message=row["error_message"],
                steps=steps,
                usage=usage,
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
        except ValueError:
            # Remaining row materialization failures (bad timestamps,
            # unknown status, non-dict step items, ...) are the same
            # corruption class.  ValidationError is a ValueError and
            # its text echoes stored content, so never chain it.
            raise PersistenceError(
                "stored agent_tasks row is corrupt"
            ) from None

    @staticmethod
    def _task_list_summary_from_row(
        row: sqlite3.Row,
    ) -> TaskListSummaryRecord:
        usage = SQLiteRepository._usage_from_raw(row["usage_json"])
        try:
            return TaskListSummaryRecord(
                id=row["id"],
                conversation_id=row["conversation_id"],
                request_id=row["request_id"],
                status=row["status"],
                error_code=row["error_code"],
                usage=usage,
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
        except ValueError:
            raise PersistenceError(
                "stored agent_tasks row is corrupt"
            ) from None

    @staticmethod
    def _approval_from_row(row: sqlite3.Row) -> ToolApprovalRecord:
        arguments = _loads_stored_json(
            row["arguments_json"],
            {},
            expected=dict,
            column="tool_approvals.arguments_json",
        )
        try:
            return ToolApprovalRecord(
                id=row["id"],
                task_id=row["task_id"],
                conversation_id=row["conversation_id"],
                tool_call_id=row["tool_call_id"],
                tool_name=row["tool_name"],
                arguments=arguments,
                status=row["status"],
                result=row["result"],
                error_code=row["error_code"],
                error_message=row["error_message"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
                expires_at=(
                    datetime.fromisoformat(row["expires_at"])
                    if "expires_at" in row.keys() and row["expires_at"]
                    else None
                ),
                decided_at=(
                    datetime.fromisoformat(row["decided_at"])
                    if row["decided_at"]
                    else None
                ),
                decided_by=(
                    row["decided_by"]
                    if "decided_by" in row.keys()
                    else None
                ),
            )
        except ValueError:
            raise PersistenceError(
                "stored tool_approvals row is corrupt"
            ) from None

    @staticmethod
    def _approval_summary_from_row(
        row: sqlite3.Row,
    ) -> ApprovalSummaryRecord:
        try:
            return ApprovalSummaryRecord(
                id=row["id"],
                task_id=row["task_id"],
                conversation_id=row["conversation_id"],
                tool_name=row["tool_name"],
                status=row["status"],
                error_code=row["error_code"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
                expires_at=(
                    datetime.fromisoformat(row["expires_at"])
                    if row["expires_at"]
                    else None
                ),
                decided_at=(
                    datetime.fromisoformat(row["decided_at"])
                    if row["decided_at"]
                    else None
                ),
            )
        except ValueError:
            raise PersistenceError(
                "stored tool_approvals row is corrupt"
            ) from None

    @staticmethod
    def _approval_list_summary_from_row(
        row: sqlite3.Row,
    ) -> ApprovalListSummaryRecord:
        try:
            return ApprovalListSummaryRecord(
                id=row["id"],
                task_id=row["task_id"],
                conversation_id=row["conversation_id"],
                tool_call_id=row["tool_call_id"],
                tool_name=row["tool_name"],
                status=row["status"],
                error_code=row["error_code"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
                expires_at=(
                    datetime.fromisoformat(row["expires_at"])
                    if row["expires_at"]
                    else None
                ),
                decided_at=(
                    datetime.fromisoformat(row["decided_at"])
                    if row["decided_at"]
                    else None
                ),
                decided_by=row["decided_by"],
            )
        except ValueError:
            raise PersistenceError(
                "stored tool_approvals row is corrupt"
            ) from None

    @staticmethod
    def _tool_operation_from_row(
        row: sqlite3.Row,
    ) -> ToolIdempotencyRecord:
        return ToolIdempotencyRecord(
            operation_key=row["operation_key"],
            tool_name=row["tool_name"],
            arguments_json=row["arguments_json"],
            status=row["status"],
            result=row["result"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )
