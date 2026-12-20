"""Opt-in retention pruning of terminal tasks/approvals/messages.

The sweep is disabled by default (``AGENT_RETENTION_DAYS`` unset
or 0) and the CLI requires an explicit ``--days``.  When it
runs, only terminal history strictly older than the retention
period is deleted: active/pending work, conversation rows, and
tool idempotency records (which keep their own
deduplication-window retention) are never touched, and rows
with unparseable, naive, or future timestamps fail closed.
"""

import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.config import MAX_RETENTION_DAYS as CONFIG_MAX_DAYS
from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import (
    MAX_RETENTION_DAYS,
    PersistenceError,
    RetentionError,
    SQLiteRepository,
    prune_database,
    validate_retention_days,
)
from app.persistence.cli import main
from app.tools.registry import ToolRegistry

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _ts(days_ago=0, **kwargs):
    return (NOW - timedelta(days=days_ago, **kwargs)).isoformat()


def _seeded(tmp_path):
    """Repository with schema created, plus a raw seeding handle."""
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation = repository.create_conversation("retention")
    raw = sqlite3.connect(database)
    raw.execute("PRAGMA busy_timeout=5000")
    return database, repository, raw, conversation.id


def _task(raw, task_id, conversation_id, status, *, finished=None,
          updated=None, created=None):
    raw.execute(
        """
        INSERT INTO agent_tasks (
            id, conversation_id, request_id, status, input_text,
            created_at, updated_at, finished_at
        ) VALUES (?, ?, ?, ?, 'input', ?, ?, ?)
        """,
        (
            task_id,
            conversation_id,
            f"req-{task_id}",
            status,
            created or _ts(90),
            updated or finished or _ts(90),
            finished,
        ),
    )


def _approval(raw, approval_id, task_id, conversation_id, status,
              *, updated=None):
    raw.execute(
        """
        INSERT INTO tool_approvals (
            id, task_id, conversation_id, tool_call_id, tool_name,
            arguments_json, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, 'tool', '{}', ?, ?, ?)
        """,
        (
            approval_id,
            task_id,
            conversation_id,
            f"call-{approval_id}",
            status,
            _ts(90),
            updated or _ts(90),
        ),
    )


def _message(raw, message_id, conversation_id, *, created=None):
    raw.execute(
        """
        INSERT INTO messages (id, conversation_id, role, content,
                              created_at)
        VALUES (?, ?, 'user', 'hello', ?)
        """,
        (message_id, conversation_id, created or _ts(90)),
    )


def _ids(raw, table):
    return {
        row[0] for row in raw.execute(f"SELECT id FROM {table}")
    }


def test_prunes_old_terminal_history_with_exact_counts(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    _task(raw, "old-done", conversation_id, "completed",
          finished=_ts(60))
    _approval(raw, "old-approval", "old-done", conversation_id,
              "approved", updated=_ts(60))
    _task(raw, "old-failed", conversation_id, "failed",
          finished=_ts(45))
    _task(raw, "recent-done", conversation_id, "completed",
          finished=_ts(5))
    _approval(raw, "recent-approval", "recent-done",
              conversation_id, "approved", updated=_ts(5))
    _message(raw, "old-message-1", conversation_id, created=_ts(60))
    _message(raw, "old-message-2", conversation_id, created=_ts(31))
    _message(raw, "recent-message", conversation_id, created=_ts(5))
    # Idempotency records keep their own retention: even an
    # ancient terminal record is not this sweep's to delete.
    raw.execute(
        """
        INSERT INTO tool_idempotency (
            operation_key, tool_name, arguments_json, status,
            created_at, updated_at
        ) VALUES ('op-old', 'tool', '{}', 'completed', ?, ?)
        """,
        (_ts(400), _ts(400)),
    )
    raw.commit()

    counts = repository.prune_terminal_history(30, now=NOW)

    assert counts == {"approvals": 1, "tasks": 2, "messages": 2}
    assert _ids(raw, "agent_tasks") == {"recent-done"}
    assert _ids(raw, "tool_approvals") == {"recent-approval"}
    assert _ids(raw, "messages") == {"recent-message"}
    # The conversation itself is always retained.
    assert _ids(raw, "conversations") == {conversation_id}
    assert repository.get_tool_operation("op-old") is not None
    # Idempotent: a second sweep finds nothing.
    assert repository.prune_terminal_history(30, now=NOW) == {
        "approvals": 0,
        "tasks": 0,
        "messages": 0,
    }
    raw.close()
    repository.close()


def test_active_and_pending_work_is_never_pruned(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    idle = repository.create_conversation("idle")
    for status in ("pending", "running", "awaiting_approval"):
        _task(raw, f"active-{status}", conversation_id, status,
              updated=_ts(90))
    _approval(raw, "pending-approval", "active-awaiting_approval",
              conversation_id, "pending", updated=_ts(90))
    # Terminal tasks carrying a live approval are kept whole:
    # deleting the task would cascade into the approval.
    _task(raw, "done-pending", conversation_id, "completed",
          finished=_ts(90))
    _approval(raw, "live-pending", "done-pending", conversation_id,
              "pending", updated=_ts(90))
    _task(raw, "done-executing", conversation_id, "failed",
          finished=_ts(90))
    _approval(raw, "live-executing", "done-executing",
              conversation_id, "executing", updated=_ts(90))
    # A decided approval whose task still awaits finalization
    # carries the recorded outcome; it is kept however old.
    _approval(raw, "decided-awaiting", "active-awaiting_approval",
              conversation_id, "approved", updated=_ts(90))
    # Messages in a conversation with active work are kept;
    # the idle conversation's old message proves the sweep ran.
    _message(raw, "busy-message", conversation_id, created=_ts(90))
    _message(raw, "idle-message", idle.id, created=_ts(90))
    raw.commit()

    counts = repository.prune_terminal_history(30, now=NOW)

    assert counts == {"approvals": 0, "tasks": 0, "messages": 1}
    assert _ids(raw, "messages") == {"busy-message"}
    assert len(_ids(raw, "agent_tasks")) == 5
    assert len(_ids(raw, "tool_approvals")) == 4
    raw.close()
    repository.close()


def test_terminal_approval_pruning_rules(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    # Old terminal approval on a retained recent task: pruned
    # independently of its task.
    _task(raw, "recent-task", conversation_id, "completed",
          finished=_ts(5))
    _approval(raw, "old-approval", "recent-task", conversation_id,
              "rejected", updated=_ts(60))
    # Recent approval on a pruned old task: deleted with the
    # task (foreign key), and counted.
    _task(raw, "old-task", conversation_id, "completed",
          finished=_ts(60))
    _approval(raw, "recent-approval", "old-task", conversation_id,
              "approved", updated=_ts(5))
    # Orphan approvals (task already gone): age decides.
    _approval(raw, "orphan-old", "gone-task", conversation_id,
              "failed", updated=_ts(60))
    _approval(raw, "orphan-recent", "gone-task", conversation_id,
              "failed", updated=_ts(5))
    raw.commit()

    counts = repository.prune_terminal_history(30, now=NOW)

    assert counts == {"approvals": 3, "tasks": 1, "messages": 0}
    assert _ids(raw, "agent_tasks") == {"recent-task"}
    assert _ids(raw, "tool_approvals") == {"orphan-recent"}
    raw.close()
    repository.close()


def test_boundary_and_unparseable_timestamps_fail_closed(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    # Exactly at the cutoff is not strictly older: kept.
    _task(raw, "at-cutoff", conversation_id, "completed",
          finished=_ts(30))
    _task(raw, "just-older", conversation_id, "completed",
          finished=_ts(30, seconds=1))
    # Legacy row without finished_at falls back to updated_at.
    _task(raw, "legacy", conversation_id, "failed",
          finished=None, updated=_ts(60))
    # Unparseable, naive, and future timestamps keep the row.
    _task(raw, "garbage", conversation_id, "completed",
          finished="not-a-timestamp", updated=_ts(60))
    _task(raw, "naive", conversation_id, "completed",
          finished="2026-01-01T00:00:00", updated=_ts(60))
    _task(raw, "future", conversation_id, "completed",
          finished=(NOW + timedelta(days=1)).isoformat())
    _message(raw, "garbage-message", conversation_id,
             created="2026-13-40T99:99:99+00:00")
    raw.commit()

    counts = repository.prune_terminal_history(30, now=NOW)

    assert counts == {"approvals": 0, "tasks": 2, "messages": 0}
    assert _ids(raw, "agent_tasks") == {
        "at-cutoff",
        "garbage",
        "naive",
        "future",
    }
    assert _ids(raw, "messages") == {"garbage-message"}
    raw.close()
    repository.close()


def test_dry_run_counts_match_and_delete_nothing(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    _task(raw, "old-task", conversation_id, "completed",
          finished=_ts(60))
    _approval(raw, "old-approval", "old-task", conversation_id,
              "approved", updated=_ts(60))
    _message(raw, "old-message", conversation_id, created=_ts(60))
    raw.commit()

    dry = repository.prune_terminal_history(
        30, dry_run=True, now=NOW
    )
    assert dry == {"approvals": 1, "tasks": 1, "messages": 1}
    assert _ids(raw, "agent_tasks") == {"old-task"}
    assert _ids(raw, "tool_approvals") == {"old-approval"}
    assert _ids(raw, "messages") == {"old-message"}

    real = repository.prune_terminal_history(30, now=NOW)
    assert real == dry
    assert _ids(raw, "agent_tasks") == set()
    raw.close()
    repository.close()


def test_prune_is_atomic_on_failure(tmp_path):
    _database, repository, raw, conversation_id = _seeded(tmp_path)
    _task(raw, "old-task", conversation_id, "completed",
          finished=_ts(60))
    _approval(raw, "old-approval", "old-task", conversation_id,
              "approved", updated=_ts(60))
    _message(raw, "old-message", conversation_id, created=_ts(60))
    # Messages are deleted last; aborting there must roll back
    # the approval and task deletes that already ran.
    raw.execute(
        """
        CREATE TRIGGER block_message_delete
        BEFORE DELETE ON messages
        BEGIN SELECT RAISE(ABORT, 'blocked'); END
        """
    )
    raw.commit()

    with pytest.raises(PersistenceError):
        repository.prune_terminal_history(30, now=NOW)

    assert _ids(raw, "agent_tasks") == {"old-task"}
    assert _ids(raw, "tool_approvals") == {"old-approval"}
    assert _ids(raw, "messages") == {"old-message"}
    raw.close()
    repository.close()


def test_retention_days_validation_and_config():
    for invalid in (0, -1, MAX_RETENTION_DAYS + 1, True, 1.5, "30"):
        with pytest.raises(ValueError):
            validate_retention_days(invalid)
    assert validate_retention_days(1) == 1
    assert validate_retention_days(MAX_RETENTION_DAYS) == (
        MAX_RETENTION_DAYS
    )
    # Config mirrors the repository cap without importing it.
    assert CONFIG_MAX_DAYS == MAX_RETENTION_DAYS
    # Disabled by default; env opt-in; invalid values rejected.
    assert Settings().retention_days == 0
    assert Settings.from_env({}).retention_days == 0
    assert (
        Settings.from_env({"AGENT_RETENTION_DAYS": "90"})
        .retention_days
        == 90
    )
    assert (
        Settings.from_env({"AGENT_RETENTION_DAYS": ""}).retention_days
        == 0
    )
    for invalid_env in ("-1", str(MAX_RETENTION_DAYS + 1), "abc"):
        with pytest.raises(ValueError):
            Settings.from_env({"AGENT_RETENTION_DAYS": invalid_env})
    with pytest.raises(ValueError):
        Settings(retention_days=True)
    with pytest.raises(ValueError):
        Settings(retention_days=-1)


def _startup_app(database, retention_days):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(database),
            retention_days=retention_days,
        ),
        model_client=MockModelClient(),
        tool_registry=ToolRegistry(),
    )


def test_startup_sweep_only_when_enabled(tmp_path):
    database, repository, raw, conversation_id = _seeded(tmp_path)
    _task(raw, "old-task", conversation_id, "completed",
          finished=_ts(60))
    _message(raw, "old-message", conversation_id, created=_ts(60))
    raw.commit()
    raw.close()
    repository.close()

    # Default (disabled): startup keeps everything.  Timestamps
    # are relative to the fixed NOW in the past, so an enabled
    # sweep would certainly delete them.
    with TestClient(_startup_app(database, 0)):
        pass
    check = SQLiteRepository(database)
    assert check.get_task("old-task") is not None
    assert len(check.list_messages(conversation_id)) == 1
    check.close()

    with TestClient(_startup_app(database, 30)) as client:
        assert client.get("/health").status_code == 200
    check = SQLiteRepository(database)
    assert check.get_task("old-task") is None
    assert check.list_messages(conversation_id) == []
    # The conversation row survives the sweep.
    assert check.get_conversation(conversation_id) is not None
    check.close()


def test_startup_reconcile_runs_before_prune(tmp_path):
    database, repository, raw, conversation_id = _seeded(tmp_path)
    # Interrupted work from a previous process: reconciliation
    # terminalizes it with a fresh timestamp, so the retention
    # sweep in the same startup must not delete the record of
    # what happened.
    _task(raw, "interrupted", conversation_id, "awaiting_approval",
          updated=_ts(90))
    _approval(raw, "executing", "interrupted", conversation_id,
              "executing", updated=_ts(90))
    raw.commit()
    raw.close()
    repository.close()

    with TestClient(_startup_app(database, 1)):
        pass
    check = SQLiteRepository(database)
    task = check.get_task("interrupted")
    assert task is not None
    assert task.status == "failed"
    assert check.get_approval("executing") is not None
    check.close()


def test_cli_prune_dry_run_then_real(tmp_path, capsys):
    database, repository, raw, conversation_id = _seeded(tmp_path)
    _task(raw, "old-task", conversation_id, "completed",
          finished=_ts(60))
    _message(raw, "old-message", conversation_id, created=_ts(60))
    raw.commit()
    raw.close()
    # The repository connection stays open (live WAL database):
    # pruning must be safe while the service runs.
    env = {"AGENT_DATABASE_PATH": str(database)}

    assert main(["prune", "--days", "30", "--dry-run"], env=env) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["action"] == "prune"
    assert report["dry_run"] is True
    assert report["retention_days"] == 30
    assert report["counts"] == {
        "approvals": 0,
        "tasks": 1,
        "messages": 1,
    }
    assert repository.get_task("old-task") is not None

    assert main(["prune", "--days", "30"], env=env) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["dry_run"] is False
    assert report["counts"] == {
        "approvals": 0,
        "tasks": 1,
        "messages": 1,
    }
    assert repository.get_task("old-task") is None
    assert repository.get_conversation(conversation_id) is not None
    repository.close()


def test_cli_prune_explicit_database_and_argument_errors(
    tmp_path, capsys
):
    database, repository, raw, conversation_id = _seeded(tmp_path)
    raw.close()
    repository.close()

    assert (
        main(
            [
                "prune",
                "--days",
                "30",
                "--database",
                str(database),
            ],
            env={},
        )
        == 0
    )
    capsys.readouterr()

    # --days is required and range-checked as an argument error.
    for argv in (
        ["prune"],
        ["prune", "--days", "0"],
        ["prune", "--days", "-5"],
        ["prune", "--days", str(MAX_RETENTION_DAYS + 1)],
        ["prune", "--days", "abc"],
    ):
        with pytest.raises(SystemExit) as excinfo:
            main(argv, env={})
        assert excinfo.value.code == 2
    capsys.readouterr()


def test_cli_prune_refuses_unusable_databases(tmp_path, capsys):
    missing = tmp_path / "missing.db"
    assert (
        main(
            ["prune", "--days", "30", "--database", str(missing)],
            env={},
        )
        == 1
    )
    # A typo must not create a fresh empty database.
    assert not missing.exists()

    assert (
        main(
            ["prune", "--days", "30", "--database", ":memory:"],
            env={},
        )
        == 1
    )
    assert (
        main(
            ["prune", "--days", "30", "--database", str(tmp_path)],
            env={},
        )
        == 1
    )

    not_sqlite = tmp_path / "notes.txt"
    not_sqlite.write_text("hello", encoding="utf-8")
    assert (
        main(
            ["prune", "--days", "30", "--database", str(not_sqlite)],
            env={},
        )
        == 1
    )
    assert not_sqlite.read_text(encoding="utf-8") == "hello"

    # A real SQLite file that is not an agent database is
    # refused without stamping the agent schema into it.
    foreign = tmp_path / "foreign.db"
    connection = sqlite3.connect(foreign)
    connection.execute("CREATE TABLE other (id INTEGER)")
    connection.commit()
    connection.close()
    assert (
        main(
            ["prune", "--days", "30", "--database", str(foreign)],
            env={},
        )
        == 1
    )
    connection = sqlite3.connect(foreign)
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    connection.close()
    assert tables == {"other"}

    # Blank AGENT_DATABASE_PATH is an error, not a silent default.
    assert (
        main(["prune", "--days", "30"], env={"AGENT_DATABASE_PATH": " "})
        == 1
    )
    capsys.readouterr()


def test_prune_database_api_validation(tmp_path):
    database, repository, raw, _conversation_id = _seeded(tmp_path)
    raw.close()
    repository.close()
    for invalid in (0, -1, MAX_RETENTION_DAYS + 1, True):
        with pytest.raises(RetentionError):
            prune_database(database, invalid)
    report = prune_database(database, 30, dry_run=True)
    assert report.counts == {
        "approvals": 0,
        "tasks": 0,
        "messages": 0,
    }
    assert report.as_dict()["dry_run"] is True
