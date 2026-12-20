"""Crash window between finishing the tool operation and the approval.

The idempotency operation is finished before the approval, so a crash
in between used to leave an ``executing`` approval that startup
reconciliation misjudged as interrupted even though the recorded
operation outcome was known.  The approval now links to its operation
at claim time and is repaired from that record, and the approval
decision plus task finalization land in a single transaction.
"""

import asyncio
import hashlib
import json

import pytest
from pydantic import BaseModel

from app.approvals import ApprovalService
from app.persistence import PersistenceError, SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class DeleteArguments(BaseModel):
    record_id: str


def delete_registry(calls: list[str], *, succeeds: bool = True) -> ToolRegistry:
    registry = ToolRegistry()

    def delete(record_id: str) -> str:
        calls.append(record_id)
        if not succeeds:
            raise RuntimeError("delete failed")
        return json.dumps(
            {"record_id": record_id, "deleted": True},
            separators=(",", ":"),
        )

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


def operation_key(record_id: str) -> str:
    arguments_json = json.dumps(
        {"record_id": record_id},
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(arguments_json.encode("utf-8")).hexdigest()
    return f"delete_record:{digest}"


def awaiting_approval(repository, record_id: str, request_id: str):
    conversation = repository.create_conversation("Finish atomicity")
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


@pytest.mark.parametrize("tool_succeeds", [True, False])
def test_retry_repairs_executing_approval_from_finished_operation(
    tool_succeeds,
):
    repository = SQLiteRepository(":memory:")
    conversation, task, approval = awaiting_approval(
        repository, "record-1", "request-repair-retry"
    )
    calls: list[str] = []
    service = ApprovalService(
        repository, delete_registry(calls, succeeds=tool_succeeds)
    )
    original_finish = repository.finish_approval_and_finalize
    attempts = {"count": 0}

    def crashing_finish(approval_id, **kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise PersistenceError("simulated crash after operation finish")
        return original_finish(approval_id, **kwargs)

    repository.finish_approval_and_finalize = crashing_finish
    with pytest.raises(PersistenceError):
        asyncio.run(service.approve(approval.id))

    # The tool ran and its outcome is recorded; the approval is still
    # executing and the task still awaiting.
    assert calls == ["record-1"]
    assert repository.get_approval(approval.id).status == "executing"
    assert repository.get_task(task.id).status == "awaiting_approval"
    operation = repository.get_tool_operation(operation_key("record-1"))
    assert operation is not None
    assert operation.status == ("completed" if tool_succeeds else "failed")

    repaired, repaired_task = asyncio.run(service.approve(approval.id))

    assert calls == ["record-1"]
    if tool_succeeds:
        assert repaired.status == "approved"
        assert "record-1" in (repaired.result or "")
        assert repaired_task is not None
        assert repaired_task.status == "completed"
        messages = repository.list_messages(conversation.id)
        assert [message.role for message in messages] == ["assistant"]
    else:
        assert repaired.status == "failed"
        assert repaired.error_code == "TOOL_EXECUTION_FAILED"
        assert repaired_task is not None
        assert repaired_task.status == "failed"
        assert repaired_task.error_code == "TOOL_EXECUTION_FAILED"

    # Repeating the decision changes nothing and never re-executes.
    again, _again_task = asyncio.run(service.approve(approval.id))
    assert again.status == repaired.status
    assert calls == ["record-1"]
    repository.close()


def test_startup_reconciliation_repairs_completed_operation(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    conversation, task, approval = awaiting_approval(
        crashed, "record-2", "request-repair-startup"
    )
    crashed.claim_approval(approval.id)
    arguments_json = json.dumps(
        {"record_id": "record-2"}, sort_keys=True, separators=(",", ":")
    )
    crashed.claim_tool_operation(
        operation_key("record-2"),
        "delete_record",
        arguments_json,
        approval_id=approval.id,
    )
    crashed.finish_tool_operation(
        operation_key("record-2"),
        status="completed",
        result='{"record_id":"record-2","deleted":true}',
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    counts = reopened.reconcile_interrupted_work()

    assert counts["approvals_finalized"] == 1
    assert counts["approvals_failed"] == 0
    assert counts["tasks_failed"] == 0
    repaired = reopened.get_approval(approval.id)
    assert repaired is not None
    assert repaired.status == "approved"
    assert "record-2" in (repaired.result or "")
    repaired_task = reopened.get_task(task.id)
    assert repaired_task is not None
    assert repaired_task.status == "completed"
    assert "record-2" in (repaired_task.output_text or "")
    messages = reopened.list_messages(conversation.id)
    assert [message.role for message in messages] == ["assistant"]
    # Idempotent: a second reconciliation changes nothing.
    assert reopened.reconcile_interrupted_work() == {
        "tasks_failed": 0,
        "approvals_failed": 0,
        "operations_failed": 0,
        "approvals_expired": 0,
        "operations_pruned": 0,
        "approvals_finalized": 0,
    }
    reopened.close()


def test_startup_reconciliation_repairs_failed_operation_error(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        crashed, "record-3", "request-repair-failed"
    )
    crashed.claim_approval(approval.id)
    arguments_json = json.dumps(
        {"record_id": "record-3"}, sort_keys=True, separators=(",", ":")
    )
    crashed.claim_tool_operation(
        operation_key("record-3"),
        "delete_record",
        arguments_json,
        approval_id=approval.id,
    )
    crashed.finish_tool_operation(
        operation_key("record-3"),
        status="failed",
        error_code="TOOL_OPERATION_OUTCOME_UNKNOWN",
        error_message="outcome unknown; verify before retrying",
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    counts = reopened.reconcile_interrupted_work()

    assert counts["approvals_finalized"] == 1
    repaired = reopened.get_approval(approval.id)
    assert repaired is not None
    assert repaired.status == "failed"
    # The recorded error is preserved, not overwritten as interrupted.
    assert repaired.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    repaired_task = reopened.get_task(task.id)
    assert repaired_task is not None
    assert repaired_task.status == "failed"
    assert repaired_task.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    reopened.close()


def test_executing_approval_with_in_progress_operation_still_interrupted(
    tmp_path,
):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        crashed, "record-4", "request-in-progress"
    )
    crashed.claim_approval(approval.id)
    arguments_json = json.dumps(
        {"record_id": "record-4"}, sort_keys=True, separators=(",", ":")
    )
    crashed.claim_tool_operation(
        operation_key("record-4"),
        "delete_record",
        arguments_json,
        approval_id=approval.id,
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    counts = reopened.reconcile_interrupted_work()

    assert counts["approvals_finalized"] == 0
    assert counts["approvals_failed"] == 1
    assert counts["operations_failed"] == 1
    interrupted = reopened.get_approval(approval.id)
    assert interrupted is not None
    assert interrupted.status == "failed"
    assert interrupted.error_code == "TOOL_APPROVAL_INTERRUPTED"
    assert reopened.get_task(task.id).status == "failed"
    reopened.close()


def test_finish_and_finalize_roll_back_together_on_failure():
    repository = SQLiteRepository(":memory:")
    conversation, task, approval = awaiting_approval(
        repository, "record-5", "request-atomic-finish"
    )
    repository.claim_approval(approval.id)
    repository._execute(
        """
        CREATE TRIGGER fail_assistant_message
        BEFORE INSERT ON messages
        BEGIN
            SELECT RAISE(ABORT, 'injected message failure');
        END
        """
    )

    with pytest.raises(PersistenceError):
        repository.finish_approval_and_finalize(
            approval.id,
            status="approved",
            result='{"record_id":"record-5","deleted":true}',
        )

    # Nothing landed: the decision did not split from the task outcome.
    assert repository.get_approval(approval.id).status == "executing"
    assert repository.get_task(task.id).status == "awaiting_approval"
    assert repository.list_messages(conversation.id) == []

    repository._execute("DROP TRIGGER fail_assistant_message")
    finished, finished_task, changed = (
        repository.finish_approval_and_finalize(
            approval.id,
            status="approved",
            result='{"record_id":"record-5","deleted":true}',
        )
    )
    assert changed
    assert finished is not None and finished.status == "approved"
    assert finished_task is not None and finished_task.status == "completed"
    assert len(repository.list_messages(conversation.id)) == 1
    repository.close()


def test_replayed_operation_links_approval_for_repair():
    repository = SQLiteRepository(":memory:")
    _conversation, _task, first = awaiting_approval(
        repository, "record-6", "request-replay-first"
    )
    calls: list[str] = []
    service = ApprovalService(repository, delete_registry(calls))
    approved, _first_task = asyncio.run(service.approve(first.id))
    assert approved.status == "approved"
    assert calls == ["record-6"]

    # A second identical approval replays the recorded operation; if
    # finishing it crashes, the retry repairs from the same record.
    _conversation, second_task, second = awaiting_approval(
        repository, "record-6", "request-replay-second"
    )
    original_finish = repository.finish_approval_and_finalize
    attempts = {"count": 0}

    def crashing_finish(approval_id, **kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise PersistenceError("simulated crash after replay")
        return original_finish(approval_id, **kwargs)

    repository.finish_approval_and_finalize = crashing_finish
    with pytest.raises(PersistenceError):
        asyncio.run(service.approve(second.id))
    assert repository.get_approval(second.id).status == "executing"

    repaired, repaired_task = asyncio.run(service.approve(second.id))
    assert repaired.status == "approved"
    assert repaired_task is not None and repaired_task.status == "completed"
    assert repository.get_task(second_task.id).status == "completed"
    assert calls == ["record-6"]
    repository.close()
