"""Startup reconciliation of work interrupted by a process crash."""

import asyncio
import hashlib
import json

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
    conversation = repository.create_conversation("Crash recovery")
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


def test_startup_reconciles_executing_approval_without_reexecuting(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        crashed, "record-42", "request-crash"
    )
    claimed, was_claimed = crashed.claim_approval(approval.id)
    assert was_claimed
    assert claimed is not None and claimed.status == "executing"
    arguments_json = json.dumps(
        {"record_id": "record-42"},
        sort_keys=True,
        separators=(",", ":"),
    )
    _operation, operation_claimed = crashed.claim_tool_operation(
        operation_key("record-42"),
        "delete_record",
        arguments_json,
    )
    assert operation_claimed
    crashed.close()

    calls: list[str] = []
    application = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application) as client:
        approval_body = client.get(f"/approvals/{approval.id}").json()
        task_body = client.get(f"/tasks/{task.id}").json()
        retried = client.post(f"/approvals/{approval.id}/approve").json()

    assert approval_body["status"] == "failed"
    assert approval_body["error_code"] == "TOOL_APPROVAL_INTERRUPTED"
    assert task_body["status"] == "failed"
    assert task_body["error_code"] == "TOOL_APPROVAL_INTERRUPTED"
    assert task_body["finished_at"] is not None
    assert retried["approval"]["status"] == "failed"
    assert calls == []

    reopened = SQLiteRepository(database)
    operation = reopened.get_tool_operation(operation_key("record-42"))
    assert operation is not None
    assert operation.status == "failed"
    assert operation.error_code == "TOOL_OPERATION_INTERRUPTED"

    # A fresh identical side effect replays the recorded failure
    # instead of executing or being blocked as in progress forever.
    _conversation, retry_task, retry_approval = awaiting_approval(
        reopened, "record-42", "request-retry"
    )
    service = ApprovalService(reopened, delete_registry(calls))
    retried_approval, retried_task = asyncio.run(
        service.approve(retry_approval.id)
    )
    assert retried_approval.status == "failed"
    assert retried_approval.error_code == "TOOL_OPERATION_INTERRUPTED"
    assert retried_task is not None and retried_task.status == "failed"
    assert reopened.get_task(retry_task.id).status == "failed"
    assert calls == []
    reopened.close()


def test_reconcile_fails_pending_and_running_tasks_idempotently(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    conversation = crashed.create_conversation("Crash recovery")
    pending = crashed.create_task(conversation.id, "pending", "request-1")
    running = crashed.create_task(conversation.id, "running", "request-2")
    crashed.mark_task_running(running.id)
    completed = crashed.create_task(conversation.id, "done", "request-3")
    crashed.mark_task_running(completed.id)
    crashed.complete_task(
        completed.id,
        output_text="done",
        steps=[],
        usage={},
        model_calls=1,
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    counts = reopened.reconcile_interrupted_work()

    assert counts["tasks_failed"] == 2
    for task_id in (pending.id, running.id):
        task = reopened.get_task(task_id)
        assert task is not None
        assert task.status == "failed"
        assert task.error_code == "TASK_INTERRUPTED"
        assert task.finished_at is not None
    restored = reopened.get_task(completed.id)
    assert restored is not None and restored.status == "completed"

    assert reopened.reconcile_interrupted_work() == {
        "tasks_failed": 0,
        "approvals_failed": 0,
        "operations_failed": 0,
        "approvals_expired": 0,
        "operations_pruned": 0,
        "approvals_finalized": 0,
    }
    reopened.close()


def test_pending_approval_survives_restart_and_still_executes(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    _conversation, task, approval = awaiting_approval(
        crashed, "record-7", "request-pending"
    )
    crashed.close()

    calls: list[str] = []
    application = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application) as client:
        pending = client.get(f"/approvals/{approval.id}").json()
        assert pending["status"] == "pending"
        assert client.get(f"/tasks/{task.id}").json()["status"] == (
            "awaiting_approval"
        )
        approved = client.post(f"/approvals/{approval.id}/approve").json()

    assert approved["approval"]["status"] == "approved"
    assert approved["task"]["status"] == "completed"
    assert calls == ["record-7"]


def test_decided_approvals_finalize_on_startup_without_reexecuting(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    conversation, approved_task, approved = awaiting_approval(
        crashed, "record-1", "request-approved"
    )
    crashed.claim_approval(approved.id)
    crashed.finish_approval(
        approved.id,
        status="approved",
        result='{"record_id":"record-1","deleted":true}',
    )
    _conversation, failed_task, failed = awaiting_approval(
        crashed, "record-2", "request-failed"
    )
    crashed.claim_approval(failed.id)
    crashed.finish_approval(
        failed.id,
        status="failed",
        error_code="TOOL_EXECUTION_FAILED",
        error_message="delete failed",
    )
    crashed.close()

    calls: list[str] = []
    application = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
        tool_registry=delete_registry(calls),
    )
    with TestClient(application) as client:
        approved_body = client.get(f"/tasks/{approved_task.id}").json()
        failed_body = client.get(f"/tasks/{failed_task.id}").json()
        messages = client.get(
            f"/conversations/{conversation.id}"
        ).json()["messages"]

    assert approved_body["status"] == "completed"
    assert "record-1" in approved_body["output_text"]
    assert failed_body["status"] == "failed"
    assert failed_body["error_code"] == "TOOL_EXECUTION_FAILED"
    assert [message["role"] for message in messages] == ["assistant"]
    assert calls == []


def test_awaiting_task_without_pending_approval_is_reconciled(tmp_path):
    database = tmp_path / "agent.db"
    crashed = SQLiteRepository(database)
    conversation, orphan, _approval = awaiting_approval(
        crashed, "record-3", "request-orphan"
    )
    # Simulate legacy/manual state: awaiting task, approval row gone.
    crashed._execute(
        "DELETE FROM tool_approvals WHERE task_id = ?",
        (orphan.id,),
    )
    _conversation, rejected_task, rejected = awaiting_approval(
        crashed, "record-4", "request-rejected"
    )
    crashed._execute(
        "UPDATE tool_approvals SET status = 'rejected' WHERE id = ?",
        (rejected.id,),
    )
    crashed.close()

    reopened = SQLiteRepository(database)
    reopened.reconcile_interrupted_work()

    orphan_task = reopened.get_task(orphan.id)
    assert orphan_task is not None
    assert orphan_task.status == "failed"
    assert orphan_task.error_code == "TASK_INTERRUPTED"
    assert reopened.get_conversation(conversation.id) is not None
    decided_task = reopened.get_task(rejected_task.id)
    assert decided_task is not None
    assert decided_task.status == "failed"
    assert decided_task.error_code == "TOOL_APPROVAL_REJECTED"
    reopened.close()
