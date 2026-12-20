"""Pending tool approvals expire after a configurable TTL."""

import asyncio
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.approvals import ApprovalService
from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import PersistenceError, SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class DeleteArguments(BaseModel):
    record_id: str


def delete_registry(calls: list[str]) -> ToolRegistry:
    registry = ToolRegistry()

    def delete(record_id: str) -> str:
        calls.append(record_id)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete a record after approval.",
            arguments_model=DeleteArguments,
            handler=delete,
            requires_approval=True,
            side_effect=True,
        )
    )
    return registry


def awaiting_approval(repository, record_id: str, request_id: str):
    conversation = repository.create_conversation("Approval expiry")
    task = repository.create_task(
        conversation.id,
        f"delete {record_id}",
        request_id,
    )
    repository.mark_task_running(task.id)
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id=f"call-{request_id}",
        tool_name="delete_record",
        arguments={"record_id": record_id},
        steps=[],
        usage={},
        model_calls=1,
    )
    return conversation, task, approval


def backdate_expiry(repository, approval_id: str, *, seconds_ago: int = 60):
    expired_at = datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)
    repository._execute(
        "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
        (expired_at.isoformat(), approval_id),
    )


def test_approval_ttl_setting_defaults_and_validation():
    assert Settings.from_env({}).approval_ttl_seconds == 86_400
    assert (
        Settings.from_env({"AGENT_APPROVAL_TTL_SECONDS": "3600"})
        .approval_ttl_seconds
        == 3600
    )
    for raw in ("0", "-1", "2592001"):
        with pytest.raises(ValueError, match="AGENT_APPROVAL_TTL_SECONDS"):
            Settings.from_env({"AGENT_APPROVAL_TTL_SECONDS": raw})
    for value in (0, -1, 2_592_001, True, 1.5):
        with pytest.raises(ValueError, match="approval_ttl_seconds"):
            Settings(approval_ttl_seconds=value)
    with pytest.raises(ValueError, match="approval_ttl_seconds"):
        SQLiteRepository(":memory:", approval_ttl_seconds=0)


def test_created_approval_persists_expires_at_from_ttl():
    repository = SQLiteRepository(":memory:", approval_ttl_seconds=3600)
    _conversation, _task, approval = awaiting_approval(
        repository, "record-1", "request-ttl"
    )

    assert approval.expires_at is not None
    assert approval.expires_at - approval.created_at == timedelta(hours=1)
    repository.close()


def test_expired_approval_cannot_be_approved_or_executed():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-2", "request-expired-approve"
    )
    backdate_expiry(repository, approval.id)
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))

    expired, expired_task = asyncio.run(service.approve(approval.id))

    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired.decided_at is not None
    assert expired_task is not None
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired_task.finished_at is not None
    assert repository.get_task(task.id).status == "failed"
    assert calls == []

    # Repeated decisions are idempotent and still never execute.
    again, again_task = asyncio.run(service.approve(approval.id))
    assert again.status == "failed"
    assert again.error_code == "TOOL_APPROVAL_EXPIRED"
    assert again_task is not None and again_task.status == "failed"
    rejected, _task_after_reject = service.reject(approval.id)
    assert rejected.status == "failed"
    assert rejected.error_code == "TOOL_APPROVAL_EXPIRED"
    assert calls == []
    repository.close()


def test_expired_approval_reject_records_expiry_not_rejection():
    repository = SQLiteRepository(":memory:")
    _conversation, _task, approval = awaiting_approval(
        repository, "record-3", "request-expired-reject"
    )
    backdate_expiry(repository, approval.id)
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))

    expired, expired_task = service.reject(approval.id)

    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired_task is not None
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert calls == []
    repository.close()


def test_unexpired_approval_still_approves_and_executes():
    repository = SQLiteRepository(":memory:", approval_ttl_seconds=3600)
    _conversation, _task, approval = awaiting_approval(
        repository, "record-4", "request-fresh"
    )
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))

    approved, task = asyncio.run(service.approve(approval.id))

    assert approved.status == "approved"
    assert task is not None and task.status == "completed"
    assert calls == ["record-4"]
    repository.close()


def test_expired_stale_approval_does_not_touch_terminal_task():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-5", "request-expired-stale"
    )
    repository._execute(
        "UPDATE agent_tasks SET status = 'completed', "
        "output_text = 'done' WHERE id = ?",
        (task.id,),
    )
    backdate_expiry(repository, approval.id)
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))

    expired, untouched = asyncio.run(service.approve(approval.id))

    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    assert untouched is not None
    assert untouched.status == "completed"
    assert untouched.output_text == "done"
    assert calls == []
    repository.close()


def test_startup_reconciliation_sweeps_expired_pending(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        crashed, "record-6", "request-sweep"
    )
    backdate_expiry(crashed, approval.id)
    _conversation, fresh_task, fresh = awaiting_approval(
        crashed, "record-7", "request-sweep-fresh"
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    counts = reopened.reconcile_interrupted_work()

    assert counts["approvals_expired"] == 1
    expired = reopened.get_approval(approval.id)
    assert expired is not None
    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    expired_task = reopened.get_task(task.id)
    assert expired_task is not None
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired_task.finished_at is not None
    # The unexpired pending approval is legitimate waiting state.
    assert reopened.get_approval(fresh.id).status == "pending"
    assert reopened.get_task(fresh_task.id).status == "awaiting_approval"
    assert reopened.reconcile_interrupted_work()["approvals_expired"] == 0
    reopened.close()


def test_app_startup_sweeps_expired_pending(tmp_path):
    database = tmp_path / "agent.db"
    seeded = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        seeded, "record-8", "request-app-sweep"
    )
    backdate_expiry(seeded, approval.id)
    seeded.close()

    calls: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(database),
            approval_ttl_seconds=60,
        ),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application) as client:
        approval_body = client.get(f"/approvals/{approval.id}").json()
        task_body = client.get(f"/tasks/{task.id}").json()

    assert approval_body["status"] == "failed"
    assert approval_body["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert approval_body["expires_at"] is not None
    assert task_body["status"] == "failed"
    assert task_body["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert calls == []


def _legacy_database(path, *, created_at: datetime) -> tuple[str, str]:
    """Build a pre-TTL database: tool_approvals has no expires_at."""
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE agent_tasks (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL,
            request_id TEXT NOT NULL, status TEXT NOT NULL,
            input_text TEXT NOT NULL, output_text TEXT, error_code TEXT,
            error_message TEXT, steps_json TEXT NOT NULL DEFAULT '[]',
            usage_json TEXT NOT NULL DEFAULT '{}',
            model_calls INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            started_at TEXT, finished_at TEXT
        );
        CREATE TABLE tool_approvals (
            id TEXT PRIMARY KEY, task_id TEXT NOT NULL,
            conversation_id TEXT NOT NULL, tool_call_id TEXT NOT NULL,
            tool_name TEXT NOT NULL, arguments_json TEXT NOT NULL,
            status TEXT NOT NULL, result TEXT, error_code TEXT,
            error_message TEXT, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL, decided_at TEXT
        );
        """
    )
    stamp = created_at.isoformat()
    connection.execute(
        "INSERT INTO conversations VALUES ('conv-1', 'legacy', ?, ?)",
        (stamp, stamp),
    )
    connection.execute(
        "INSERT INTO agent_tasks (id, conversation_id, request_id, status,"
        " input_text, created_at, updated_at) VALUES"
        " ('task-1', 'conv-1', 'request-legacy', 'awaiting_approval',"
        " 'delete record-9', ?, ?)",
        (stamp, stamp),
    )
    connection.execute(
        "INSERT INTO tool_approvals (id, task_id, conversation_id,"
        " tool_call_id, tool_name, arguments_json, status, created_at,"
        " updated_at) VALUES ('approval-1', 'task-1', 'conv-1', 'call-1',"
        " 'delete_record', '{\"record_id\": \"record-9\"}', 'pending', ?, ?)",
        (stamp, stamp),
    )
    connection.commit()
    connection.close()
    return "task-1", "approval-1"


def test_legacy_pending_approval_backfills_expiry_and_expires_on_read(
    tmp_path,
):
    database = tmp_path / "legacy.db"
    created_at = datetime.now(timezone.utc) - timedelta(hours=25)
    task_id, approval_id = _legacy_database(database, created_at=created_at)

    repository = SQLiteRepository(database)
    # The backfilled expiry is already due, so the first read lazily
    # terminalizes the approval instead of reporting it pending.
    approval = repository.get_approval(approval_id)
    assert approval is not None
    assert approval.expires_at == created_at + timedelta(hours=24)
    assert approval.status == "failed"
    assert approval.error_code == "TOOL_APPROVAL_EXPIRED"

    counts = repository.reconcile_interrupted_work()
    assert counts["approvals_expired"] == 0
    assert repository.get_task(task_id).status == "failed"
    repository.close()


def test_legacy_fresh_pending_approval_survives_reconciliation(tmp_path):
    database = tmp_path / "legacy-fresh.db"
    created_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    task_id, approval_id = _legacy_database(database, created_at=created_at)

    repository = SQLiteRepository(database)
    counts = repository.reconcile_interrupted_work()

    assert counts["approvals_expired"] == 0
    approval = repository.get_approval(approval_id)
    assert approval is not None and approval.status == "pending"
    assert approval.expires_at == created_at + timedelta(hours=24)
    assert repository.get_task(task_id).status == "awaiting_approval"
    repository.close()


def test_due_pending_approval_expires_lazily_on_approval_reads():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-lazy-1", "request-lazy-get"
    )
    _conversation, listed_task, listed = awaiting_approval(
        repository, "record-lazy-2", "request-lazy-list"
    )
    # The TTL passes inside a long-lived process: no restart and no
    # approve/reject attempt happens before these reads.
    backdate_expiry(repository, approval.id)
    backdate_expiry(repository, listed.id)

    expired = repository.get_approval(approval.id)

    assert expired is not None
    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired.decided_at is not None
    expired_task = repository.get_task(task.id)
    assert expired_task is not None
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert expired_task.finished_at is not None

    listed_approvals = repository.list_approvals(listed_task.id)
    assert [item.status for item in listed_approvals] == ["failed"]
    assert listed_approvals[0].error_code == "TOOL_APPROVAL_EXPIRED"
    assert repository.get_task(listed_task.id).status == "failed"

    # Repeated reads are idempotent: the decision timestamp is stable.
    again = repository.get_approval(approval.id)
    assert again is not None
    assert again.decided_at == expired.decided_at
    repository.close()


def test_due_pending_approval_expires_lazily_on_task_reads():
    repository = SQLiteRepository(":memory:")
    conversation, task, approval = awaiting_approval(
        repository, "record-lazy-3", "request-lazy-task-get"
    )
    listed_conversation, listed_task, listed = awaiting_approval(
        repository, "record-lazy-4", "request-lazy-task-list"
    )
    backdate_expiry(repository, approval.id)
    backdate_expiry(repository, listed.id)

    # Reading the task first (before any approval read) already
    # observes the terminal state instead of awaiting_approval.
    expired_task = repository.get_task(task.id)
    assert expired_task is not None
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert repository.get_approval(approval.id).status == "failed"

    listed_tasks = repository.list_tasks(listed_conversation.id)
    assert [item.status for item in listed_tasks] == ["failed"]
    assert listed_tasks[0].error_code == "TOOL_APPROVAL_EXPIRED"
    assert repository.get_approval(listed.id).status == "failed"
    assert conversation.id != listed_conversation.id
    repository.close()


def test_unexpired_pending_approval_survives_reads():
    repository = SQLiteRepository(":memory:", approval_ttl_seconds=3600)
    conversation, task, approval = awaiting_approval(
        repository, "record-lazy-5", "request-lazy-fresh"
    )

    assert repository.get_approval(approval.id).status == "pending"
    assert [
        item.status for item in repository.list_approvals(task.id)
    ] == ["pending"]
    assert repository.get_task(task.id).status == "awaiting_approval"
    assert [
        item.status for item in repository.list_tasks(conversation.id)
    ] == ["awaiting_approval"]
    fresh = repository.get_approval(approval.id)
    assert fresh is not None and fresh.decided_at is None
    repository.close()


def test_lazy_expiry_does_not_touch_terminal_task():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-lazy-6", "request-lazy-stale"
    )
    repository._execute(
        "UPDATE agent_tasks SET status = 'completed', "
        "output_text = 'done' WHERE id = ?",
        (task.id,),
    )
    backdate_expiry(repository, approval.id)

    expired = repository.get_approval(approval.id)

    assert expired is not None
    assert expired.status == "failed"
    assert expired.error_code == "TOOL_APPROVAL_EXPIRED"
    untouched = repository.get_task(task.id)
    assert untouched is not None
    assert untouched.status == "completed"
    assert untouched.output_text == "done"
    repository.close()


def test_lazy_expiry_rolls_back_as_one_transaction():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-lazy-7", "request-lazy-atomic"
    )
    backdate_expiry(repository, approval.id)
    # Fail the conversation timestamp update, the last write of the
    # expiry sweep: the approval and task updates must roll back too.
    repository._execute(
        "CREATE TRIGGER fail_conversation_update "
        "BEFORE UPDATE ON conversations "
        "BEGIN SELECT RAISE(ABORT, 'injected failure'); END"
    )
    with pytest.raises(PersistenceError):
        repository.get_approval(approval.id)
    repository._execute("DROP TRIGGER fail_conversation_update")

    # Nothing was half-expired; the next read expires cleanly.
    raw = repository._fetch_one(
        "SELECT status FROM tool_approvals WHERE id = ?", (approval.id,)
    )
    assert raw["status"] == "pending"
    expired = repository.get_approval(approval.id)
    assert expired is not None and expired.status == "failed"
    assert repository.get_task(task.id).status == "failed"
    repository.close()


def test_http_reads_observe_lazy_expiry_without_restart(tmp_path):
    calls: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            approval_ttl_seconds=60,
        ),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application) as client:
        # Seed and expire the approval while the app is already
        # running, so startup reconciliation cannot be what sweeps it.
        repository = application.state.repository
        _conversation, task, approval = awaiting_approval(
            repository, "record-lazy-8", "request-lazy-http"
        )
        backdate_expiry(repository, approval.id)

        approval_body = client.get(f"/approvals/{approval.id}").json()
        task_body = client.get(f"/tasks/{task.id}").json()

    assert approval_body["status"] == "failed"
    assert approval_body["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert task_body["status"] == "failed"
    assert task_body["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert calls == []
