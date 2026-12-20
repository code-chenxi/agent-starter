"""Terminal idempotency records are pruned after a retention period.

Retention is the deduplication window for side-effect tools: while a
terminal record lives, an identical approval replays its recorded
outcome; once startup pruning deletes it, identical arguments execute
again.  The default retention is a conservative 30 days.
"""

import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.approvals import ApprovalService
from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import SQLiteRepository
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
    conversation = repository.create_conversation("Idempotency retention")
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


def seed_operation(
    repository,
    operation_key: str,
    *,
    status: str,
    age_seconds: int,
):
    repository.claim_tool_operation(
        operation_key,
        "delete_record",
        '{"record_id": "seeded"}',
    )
    if status != "in_progress":
        repository.finish_tool_operation(
            operation_key,
            status=status,
            result="seeded-result" if status == "completed" else None,
            error_code=None if status == "completed" else "SEEDED_FAILURE",
            error_message=(
                None if status == "completed" else "seeded failure"
            ),
        )
    stamp = (
        datetime.now(timezone.utc) - timedelta(seconds=age_seconds)
    ).isoformat()
    repository._execute(
        "UPDATE tool_idempotency SET created_at = ?, updated_at = ? "
        "WHERE operation_key = ?",
        (stamp, stamp, operation_key),
    )


def test_retention_setting_defaults_and_validation():
    assert Settings.from_env({}).idempotency_retention_seconds == 2_592_000
    assert (
        Settings.from_env(
            {"AGENT_IDEMPOTENCY_RETENTION_SECONDS": "604800"}
        ).idempotency_retention_seconds
        == 604800
    )
    for raw in ("0", "-1", "31536001"):
        with pytest.raises(
            ValueError, match="AGENT_IDEMPOTENCY_RETENTION_SECONDS"
        ):
            Settings.from_env(
                {"AGENT_IDEMPOTENCY_RETENTION_SECONDS": raw}
            )
    for value in (0, -1, 31_536_001, True, 1.5):
        with pytest.raises(
            ValueError, match="idempotency_retention_seconds"
        ):
            Settings(idempotency_retention_seconds=value)
    with pytest.raises(ValueError, match="idempotency_retention_seconds"):
        SQLiteRepository(":memory:", idempotency_retention_seconds=0)


def test_startup_prunes_only_over_age_terminal_records():
    repository = SQLiteRepository(
        ":memory:", idempotency_retention_seconds=3600
    )
    seed_operation(
        repository, "old-completed", status="completed", age_seconds=7200
    )
    seed_operation(
        repository, "old-failed", status="failed", age_seconds=7200
    )
    seed_operation(
        repository, "fresh-completed", status="completed", age_seconds=60
    )
    seed_operation(
        repository,
        "inside-retention",
        status="failed",
        age_seconds=3540,
    )
    seed_operation(
        repository,
        "old-in-progress",
        status="in_progress",
        age_seconds=7200,
    )

    counts = repository.reconcile_interrupted_work()

    assert counts["operations_pruned"] == 2
    assert repository.get_tool_operation("old-completed") is None
    assert repository.get_tool_operation("old-failed") is None
    assert (
        repository.get_tool_operation("fresh-completed").status
        == "completed"
    )
    assert (
        repository.get_tool_operation("inside-retention").status
        == "failed"
    )
    # The interrupted in_progress record is failed with a fresh
    # timestamp by the same reconciliation, so its retention clock
    # starts now and it is not pruned by this sweep.
    interrupted = repository.get_tool_operation("old-in-progress")
    assert interrupted is not None
    assert interrupted.status == "failed"
    assert interrupted.error_code == "TOOL_OPERATION_INTERRUPTED"
    assert (
        datetime.now(timezone.utc) - interrupted.updated_at
        < timedelta(minutes=5)
    )
    # Repeated reconciliation prunes nothing further.
    assert repository.reconcile_interrupted_work()["operations_pruned"] == 0
    repository.close()


def test_default_retention_keeps_recent_terminal_records():
    repository = SQLiteRepository(":memory:")
    seed_operation(
        repository,
        "week-old",
        status="completed",
        age_seconds=7 * 86_400,
    )
    seed_operation(
        repository,
        "month-old",
        status="completed",
        age_seconds=31 * 86_400,
    )

    counts = repository.reconcile_interrupted_work()

    # Default retention is 30 days: a week-old record still
    # deduplicates, a 31-day-old record is pruned.
    assert counts["operations_pruned"] == 1
    assert repository.get_tool_operation("week-old") is not None
    assert repository.get_tool_operation("month-old") is None
    repository.close()


def test_repair_reads_terminal_record_before_pruning_it():
    repository = SQLiteRepository(":memory:")
    _conversation, task, approval = awaiting_approval(
        repository, "record-repair", "request-repair-prune"
    )
    claimed_approval, claimed = repository.claim_approval(approval.id)
    assert claimed and claimed_approval is not None
    repository.claim_tool_operation(
        "delete_record:repair",
        "delete_record",
        '{"record_id": "record-repair"}',
        approval_id=approval.id,
    )
    repository.finish_tool_operation(
        "delete_record:repair",
        status="completed",
        result='{"record_id": "record-repair", "deleted": true}',
    )
    # Crash window: the operation finished long ago, the approval
    # never did.  Startup repair must read the recorded outcome
    # before retention pruning may delete the record.
    stamp = (
        datetime.now(timezone.utc) - timedelta(days=90)
    ).isoformat()
    repository._execute(
        "UPDATE tool_idempotency SET updated_at = ? "
        "WHERE operation_key = 'delete_record:repair'",
        (stamp,),
    )

    counts = repository.reconcile_interrupted_work()

    repaired = repository.get_approval(approval.id)
    assert repaired is not None
    assert repaired.status == "approved"
    assert repaired.result == (
        '{"record_id": "record-repair", "deleted": true}'
    )
    assert repository.get_task(task.id).status == "completed"
    assert counts["operations_pruned"] == 1
    assert repository.get_tool_operation("delete_record:repair") is None
    repository.close()


def test_prune_never_deletes_record_linked_from_executing_approval():
    repository = SQLiteRepository(":memory:")
    _conversation, _task, approval = awaiting_approval(
        repository, "record-linked", "request-linked-prune"
    )
    _claimed_approval, claimed = repository.claim_approval(approval.id)
    assert claimed
    repository.claim_tool_operation(
        "delete_record:linked",
        "delete_record",
        '{"record_id": "record-linked"}',
        approval_id=approval.id,
    )
    repository.finish_tool_operation(
        "delete_record:linked",
        status="completed",
        result="done",
    )
    stamp = (
        datetime.now(timezone.utc) - timedelta(days=90)
    ).isoformat()
    repository._execute(
        "UPDATE tool_idempotency SET updated_at = ? "
        "WHERE operation_key = 'delete_record:linked'",
        (stamp,),
    )

    pruned = repository._transaction(
        lambda connection: repository._prune_expired_tool_operations(
            connection, datetime.now(timezone.utc)
        )
    )

    assert pruned == 0
    assert repository.get_tool_operation("delete_record:linked") is not None
    repository.close()


def test_identical_arguments_replay_until_record_is_pruned():
    repository = SQLiteRepository(
        ":memory:", idempotency_retention_seconds=3600
    )
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))

    _conversation, _task, first = awaiting_approval(
        repository, "record-replay", "request-replay-1"
    )
    approved, _task = asyncio.run(service.approve(first.id))
    assert approved.status == "approved"
    assert calls == ["record-replay"]

    # Inside the retention window an identical approval replays the
    # recorded outcome instead of executing the side effect again.
    _conversation, _task, second = awaiting_approval(
        repository, "record-replay", "request-replay-2"
    )
    replayed, _task = asyncio.run(service.approve(second.id))
    assert replayed.status == "approved"
    assert calls == ["record-replay"]

    # Age the terminal record past retention and sweep at startup.
    stamp = (
        datetime.now(timezone.utc) - timedelta(seconds=7200)
    ).isoformat()
    repository._execute(
        "UPDATE tool_idempotency SET updated_at = ?", (stamp,)
    )
    counts = repository.reconcile_interrupted_work()
    assert counts["operations_pruned"] == 1

    # Safety boundary: after pruning, identical arguments are no
    # longer recognized as a replay and execute again.
    _conversation, _task, third = awaiting_approval(
        repository, "record-replay", "request-replay-3"
    )
    reexecuted, _task = asyncio.run(service.approve(third.id))
    assert reexecuted.status == "approved"
    assert calls == ["record-replay", "record-replay"]
    repository.close()


def test_app_startup_prunes_with_configured_retention(tmp_path):
    database = tmp_path / "agent.db"
    seeded = SQLiteRepository(database)
    seed_operation(
        seeded, "old-completed", status="completed", age_seconds=7200
    )
    seed_operation(
        seeded, "fresh-completed", status="completed", age_seconds=60
    )
    seeded.close()

    calls: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(database),
            idempotency_retention_seconds=3600,
        ),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application):
        repository = application.state.repository
        assert repository.get_tool_operation("old-completed") is None
        assert (
            repository.get_tool_operation("fresh-completed") is not None
        )
    assert calls == []
