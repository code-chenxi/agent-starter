import asyncio
import hashlib
import json
import logging
import sqlite3
import threading

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.agent.loop import AgentLoop
from app.approvals import ApprovalService
from app.core.config import Settings
from app.main import create_app
from app.models.base import ModelResponse, ToolCall
from app.models.mock import MockModelClient
from app.persistence import PersistenceError, SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class DeleteArguments(BaseModel):
    record_id: str


class ScriptedToolModel(MockModelClient):
    pass


def approval_registry(calls: list[str]) -> ToolRegistry:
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
        )
    )
    return registry


def make_client(tmp_path, calls, database=None):
    database = database or str(tmp_path / "agent.db")
    application = create_app(
        Settings(model_mode="mock", database_path=database),
        model_client=MockModelClient(),
        tool_registry=approval_registry(calls),
    )
    return application


def test_agent_loop_stops_before_executing_approval_tool():
    calls: list[str] = []
    model = ScriptedToolModel()
    loop = AgentLoop(
        model,
        approval_registry(calls),
        max_steps=3,
    )

    result = asyncio.run(loop.run("delete record-9"))

    assert result.stopped_reason == "approval_required"
    assert calls == []
    assert result.steps[0].status == "pending_approval"
    assert result.steps[0].error_code == "APPROVAL_REQUIRED"
    assert result.model_calls == 1


def test_approve_executes_once_and_completes_task_and_conversation(tmp_path):
    calls: list[str] = []
    application = make_client(tmp_path, calls)

    with TestClient(application) as client:
        run = client.post(
            "/agent",
            json={"text": "delete record-42"},
        )
        assert run.status_code == 200
        body = run.json()
        assert body["status"] == "approval_required"
        assert body["pending_action"] == {
            "tool": "delete_record",
            "arguments": {"record_id": "record-42"},
        }
        approval_id = body["approval_id"]
        task_id = body["task_id"]
        conversation_id = body["conversation_id"]
        assert calls == []

        pending = client.get(f"/approvals/{approval_id}").json()
        assert pending["status"] == "pending"
        assert client.get(f"/tasks/{task_id}").json()["status"] == "awaiting_approval"

        approved = client.post(f"/approvals/{approval_id}/approve")
        repeated = client.post(f"/approvals/{approval_id}/approve")
        task = client.get(f"/tasks/{task_id}").json()
        conversation = client.get(
            f"/conversations/{conversation_id}"
        ).json()

    assert approved.status_code == 200
    assert approved.json()["approval"]["status"] == "approved"
    assert "deleted" in approved.json()["approval"]["result"]
    assert repeated.status_code == 200
    assert repeated.json()["approval"]["status"] == "approved"
    assert calls == ["record-42"]
    assert task["status"] == "completed"
    assert [step["status"] for step in task["steps"]] == [
        "pending_approval",
        "completed",
    ]
    assert [message["role"] for message in conversation["messages"]] == [
        "user",
        "assistant",
    ]


def test_async_approval_tool_executes_after_review(tmp_path):
    calls: list[str] = []

    async def delete(record_id: str) -> str:
        await asyncio.sleep(0)
        calls.append(record_id)
        return json.dumps(
            {"record_id": record_id, "deleted": True},
            separators=(",", ":"),
        )

    registry = ToolRegistry()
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
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "async-approval.db"),
        ),
        model_client=MockModelClient(),
        tool_registry=registry,
    )

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete async-record"},
        ).json()
        approved = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        task = client.get(f"/tasks/{pending['task_id']}").json()

    assert calls == ["async-record"]
    assert approved.status_code == 200
    assert approved.json()["approval"]["status"] == "approved"
    assert task["status"] == "completed"


def test_stale_pending_approval_does_not_execute_after_task_fails(tmp_path):
    calls: list[str] = []
    application = make_client(tmp_path, calls)

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete record-stale"},
        ).json()
        application.state.repository.fail_task(
            pending["task_id"],
            error_code="CLIENT_DISCONNECTED",
            error_message="late cancellation",
        )

        approved = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        repeated = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        task = client.get(f"/tasks/{pending['task_id']}").json()

    assert calls == []
    assert approved.status_code == 200
    assert approved.json()["approval"]["status"] == "failed"
    assert approved.json()["approval"]["error_code"] == "TOOL_APPROVAL_STALE"
    assert repeated.json()["approval"]["status"] == "failed"
    assert task["status"] == "failed"
    assert task["error_code"] == "CLIENT_DISCONNECTED"


def test_approved_tool_timeout_fails_approval_and_task(tmp_path):
    calls: list[str] = []

    async def slow_delete(record_id: str) -> str:
        calls.append(record_id)
        await asyncio.sleep(0.05)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry = ToolRegistry(default_timeout_seconds=0.01)
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Slow approved action.",
            arguments_model=DeleteArguments,
            handler=slow_delete,
            requires_approval=True,
        )
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "approval-timeout.db"),
        ),
        model_client=MockModelClient(),
        tool_registry=registry,
    )

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete slow-record"},
        ).json()
        first = client.post(f"/approvals/{pending['approval_id']}/approve")
        repeated = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        task = client.get(f"/tasks/{pending['task_id']}").json()

    assert calls == ["slow-record"]
    assert first.status_code == 200
    assert first.json()["approval"]["status"] == "failed"
    assert first.json()["approval"]["error_code"] == "TOOL_TIMEOUT"
    assert repeated.json()["approval"]["status"] == "failed"
    assert task["status"] == "failed"
    assert task["error_code"] == "TOOL_TIMEOUT"


def test_approved_side_effect_timeout_is_not_retried(tmp_path):
    calls: list[str] = []

    async def slow_delete(record_id: str) -> str:
        calls.append(record_id)
        await asyncio.sleep(0.05)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry = ToolRegistry(default_timeout_seconds=0.01)
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Slow approved side effect.",
            arguments_model=DeleteArguments,
            handler=slow_delete,
            requires_approval=True,
            side_effect=True,
        )
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "approval-side-effect-timeout.db"),
        ),
        model_client=MockModelClient(),
        tool_registry=registry,
    )

    with TestClient(application) as client:
        first_pending = client.post(
            "/agent",
            json={"text": "delete record-once"},
        ).json()
        second_pending = client.post(
            "/agent",
            json={"text": "delete record-once"},
        ).json()
        first = client.post(
            f"/approvals/{first_pending['approval_id']}/approve"
        )
        second = client.post(
            f"/approvals/{second_pending['approval_id']}/approve"
        )
        repeated = client.post(
            f"/approvals/{second_pending['approval_id']}/approve"
        )
        first_task = client.get(
            f"/tasks/{first_pending['task_id']}"
        ).json()
        second_task = client.get(
            f"/tasks/{second_pending['task_id']}"
        ).json()

    assert calls == ["record-once"]
    # A timed-out side effect may already have acted, so the outcome
    # is recorded as unknown rather than a definite failure, and an
    # identical retry replays that instead of re-executing.
    assert first.json()["approval"]["status"] == "failed"
    assert (
        first.json()["approval"]["error_code"]
        == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    )
    assert second.json()["approval"]["status"] == "failed"
    assert (
        second.json()["approval"]["error_code"]
        == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    )
    assert repeated.json()["approval"]["status"] == "failed"
    assert first_task["status"] == "failed"
    assert second_task["status"] == "failed"
    assert second_task["error_code"] == "TOOL_OPERATION_OUTCOME_UNKNOWN"


def test_sync_side_effect_landing_after_timeout_records_unknown_outcome(
    tmp_path,
    caplog,
):
    calls: list[str] = []
    effects: list[str] = []
    release = threading.Event()
    landed = threading.Event()

    def slow_sync_delete(record_id: str) -> str:
        calls.append(record_id)
        # The worker thread cannot be terminated by the timeout; it
        # lands the side effect only after the failure is reported.
        release.wait(timeout=5)
        effects.append(record_id)
        landed.set()
        return json.dumps({"record_id": record_id, "deleted": True})

    registry = ToolRegistry(default_timeout_seconds=0.01)
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Slow synchronous approved side effect.",
            arguments_model=DeleteArguments,
            handler=slow_sync_delete,
            requires_approval=True,
            side_effect=True,
        )
    )
    repository = SQLiteRepository(tmp_path / "sync-timeout.db")
    service = ApprovalService(repository, registry)

    def make_approval(tag: str) -> str:
        conversation = repository.create_conversation(tag)
        task = repository.create_task(
            conversation.id,
            "delete sync-once",
            f"request-{tag}",
        )
        repository.mark_task_running(task.id)
        approval = repository.create_approval_for_task(
            task.id,
            conversation.id,
            tool_call_id=f"call-{tag}",
            tool_name="delete_record",
            arguments={"record_id": "sync-once"},
            steps=[],
            usage={},
            model_calls=1,
        )
        return approval.id

    async def scenario():
        approval, task = await service.approve(make_approval("first"))
        assert effects == []
        release.set()
        async with asyncio.timeout(5):
            while not landed.is_set():
                await asyncio.sleep(0.01)
            # Let the late-completion callback run.
            await asyncio.sleep(0.05)
        retried, retried_task = await service.approve(
            make_approval("second")
        )
        return approval, task, retried, retried_task

    with caplog.at_level(logging.WARNING, logger="app.tools.registry"):
        approval, task, retried, retried_task = asyncio.run(scenario())

    operation_key = (
        "delete_record:"
        + hashlib.sha256(b'{"record_id":"sync-once"}').hexdigest()
    )
    operation = repository.get_tool_operation(operation_key)

    assert calls == ["sync-once"]
    assert effects == ["sync-once"]
    assert approval.status == "failed"
    assert approval.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    assert approval.error_message is not None
    assert "勿直接重试" in approval.error_message
    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    assert operation is not None
    assert operation.status == "failed"
    assert operation.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    # The identical retry replays the unknown outcome; the handler
    # is not executed a second time.
    assert retried.status == "failed"
    assert retried.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    assert retried_task is not None
    assert retried_task.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    assert "tool.handler.late_completion" in caplog.text
    assert '"outcome":"completed"' in caplog.text

    repository.close()


@pytest.mark.parametrize("side_effect", [False, True])
def test_cancelled_approval_terminalizes_execution_and_idempotency(
    tmp_path,
    side_effect,
):
    calls: list[str] = []
    entered = asyncio.Event()

    async def blocking_delete(record_id: str) -> str:
        calls.append(record_id)
        entered.set()
        await asyncio.Event().wait()
        return json.dumps({"record_id": record_id, "deleted": True})

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Blocking delete for cancellation coverage.",
            arguments_model=DeleteArguments,
            handler=blocking_delete,
            requires_approval=True,
            side_effect=side_effect,
        )
    )
    repository = SQLiteRepository(tmp_path / "cancelled-approval.db")
    conversation = repository.create_conversation("Cancelled approval")
    task = repository.create_task(
        conversation.id,
        "delete cancel-once",
        "request-cancel-once",
    )
    repository.mark_task_running(task.id)
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id="cancel-call",
        tool_name="delete_record",
        arguments={"record_id": "cancel-once"},
        steps=[],
        usage={},
        model_calls=1,
    )
    service = ApprovalService(repository, registry)

    async def cancel_execution() -> None:
        running = asyncio.create_task(service.approve(approval.id))
        async with asyncio.timeout(1):
            await entered.wait()
        running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await running

    asyncio.run(cancel_execution())

    cancelled = repository.get_approval(approval.id)
    failed_task = repository.get_task(task.id)
    operation_key = (
        "delete_record:"
        + hashlib.sha256(b'{"record_id":"cancel-once"}').hexdigest()
    )
    operation = repository.get_tool_operation(operation_key)

    assert calls == ["cancel-once"]
    assert cancelled is not None
    assert cancelled.status == "failed"
    assert cancelled.error_code == "CLIENT_DISCONNECTED"
    assert cancelled.decided_at is not None
    assert failed_task is not None
    assert failed_task.status == "failed"
    assert failed_task.error_code == "CLIENT_DISCONNECTED"
    assert failed_task.finished_at is not None

    if side_effect:
        assert operation is not None
        assert operation.status == "failed"
        # The request outcome is known, but the claimed side effect
        # may still land, so the operation records an unknown outcome.
        assert operation.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"

        retry_conversation = repository.create_conversation("Retry approval")
        retry_task = repository.create_task(
            retry_conversation.id,
            "delete cancel-once",
            "request-cancel-retry",
        )
        repository.mark_task_running(retry_task.id)
        retry_approval = repository.create_approval_for_task(
            retry_task.id,
            retry_conversation.id,
            tool_call_id="retry-call",
            tool_name="delete_record",
            arguments={"record_id": "cancel-once"},
            steps=[],
            usage={},
            model_calls=1,
        )
        retried, retried_task = asyncio.run(
            service.approve(retry_approval.id)
        )

        assert calls == ["cancel-once"]
        assert retried.status == "failed"
        assert retried.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
        assert retried_task is not None
        assert retried_task.status == "failed"
        assert retried_task.error_code == "TOOL_OPERATION_OUTCOME_UNKNOWN"
    else:
        assert operation is None

    repository.close()


def test_reject_prevents_execution_and_later_approve_is_ignored(tmp_path):
    calls: list[str] = []
    with TestClient(make_client(tmp_path, calls)) as client:
        run = client.post(
            "/agent",
            json={"text": "delete record-7"},
        ).json()
        approval_id = run["approval_id"]
        rejected = client.post(f"/approvals/{approval_id}/reject")
        repeated_reject = client.post(f"/approvals/{approval_id}/reject")
        late_approve = client.post(f"/approvals/{approval_id}/approve")
        task = client.get(f"/tasks/{run['task_id']}").json()

    assert rejected.status_code == 200
    assert rejected.json()["approval"]["status"] == "rejected"
    assert rejected.json()["approval"]["error_code"] is None
    assert rejected.json()["task"]["status"] == "failed"
    assert rejected.json()["task"]["error_code"] == "TOOL_APPROVAL_REJECTED"
    assert repeated_reject.status_code == 200
    assert repeated_reject.json()["approval"]["status"] == "rejected"
    assert repeated_reject.json()["task"]["error_code"] == (
        "TOOL_APPROVAL_REJECTED"
    )
    assert late_approve.json()["approval"]["status"] == "rejected"
    assert calls == []
    assert task["status"] == "failed"
    assert task["error_code"] == "TOOL_APPROVAL_REJECTED"


def test_reject_after_task_is_terminal_resolves_approval_as_stale(tmp_path):
    calls: list[str] = []
    application = make_client(tmp_path, calls)

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete record-stale-reject"},
        ).json()
        application.state.repository.fail_task(
            pending["task_id"],
            error_code="CLIENT_DISCONNECTED",
            error_message="late cancellation",
        )

        rejected = client.post(
            f"/approvals/{pending['approval_id']}/reject"
        )
        repeated_reject = client.post(
            f"/approvals/{pending['approval_id']}/reject"
        )
        late_approve = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        task = client.get(f"/tasks/{pending['task_id']}").json()

    assert calls == []
    assert rejected.status_code == 200
    assert rejected.json()["approval"]["status"] == "failed"
    assert rejected.json()["approval"]["error_code"] == "TOOL_APPROVAL_STALE"
    assert rejected.json()["task"]["status"] == "failed"
    assert rejected.json()["task"]["error_code"] == "CLIENT_DISCONNECTED"
    assert repeated_reject.json()["approval"]["status"] == "failed"
    assert repeated_reject.json()["approval"]["error_code"] == (
        "TOOL_APPROVAL_STALE"
    )
    assert late_approve.json()["approval"]["status"] == "failed"
    assert late_approve.json()["approval"]["error_code"] == (
        "TOOL_APPROVAL_STALE"
    )
    assert task["status"] == "failed"
    assert task["error_code"] == "CLIENT_DISCONNECTED"


@pytest.mark.parametrize("stream", [False, True])
def test_tool_failure_before_approval_still_returns_pending_action(
    tmp_path,
    stream,
):
    calls: list[str] = []
    registry = approval_registry(calls)

    class EmptyArguments(BaseModel):
        pass

    def broken_tool() -> str:
        raise RuntimeError("internal")

    registry.register(
        ToolSpec(
            name="broken",
            description="Fails before the approval tool is chosen.",
            arguments_model=EmptyArguments,
            handler=broken_tool,
        )
    )

    class FailureThenApprovalModel(MockModelClient):
        def __init__(self):
            self.responses = [
                ModelResponse(
                    tool_calls=[
                        ToolCall(id="bad-1", name="broken", arguments={})
                    ]
                ),
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="delete-1",
                            name="delete_record",
                            arguments={"record_id": "record-after-failure"},
                        )
                    ]
                ),
            ]

        async def generate(self, messages, tools=None):
            return self.responses.pop(0)

    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / f"approval-after-failure-{stream}.db"),
        ),
        model_client=FailureThenApprovalModel(),
        tool_registry=registry,
    )

    with TestClient(application) as client:
        if stream:
            response = client.post(
                "/agent/stream",
                json={"text": "try, then delete"},
            )
            done = json.loads(
                response.text.strip().split("\n\n")[-1].split("data: ", 1)[1]
            )
            assert response.status_code == 200
            assert done["ok"] is True
            assert done["status"] == "approval_required"
            approval_id = done["approval_id"]
            task_id = done["task_id"]
        else:
            response = client.post(
                "/agent",
                json={"text": "try, then delete"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "approval_required"
            assert body["pending_action"] == {
                "tool": "delete_record",
                "arguments": {"record_id": "record-after-failure"},
            }
            approval_id = body["approval_id"]
            task_id = body["task_id"]

        approval = client.get(f"/approvals/{approval_id}").json()
        task = client.get(f"/tasks/{task_id}").json()

    assert calls == []
    assert approval["status"] == "pending"
    assert task["status"] == "awaiting_approval"
    assert [step["status"] for step in task["steps"]] == [
        "failed",
        "pending_approval",
    ]


@pytest.mark.parametrize("tool_succeeds", [True, False])
def test_approve_retry_reconciles_task_after_finalization_failure(
    tmp_path,
    tool_succeeds,
):
    calls: list[str] = []
    registry = ToolRegistry()

    def delete(record_id: str) -> str:
        calls.append(record_id)
        if not tool_succeeds:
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
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(
                tmp_path / f"finalize-retry-{tool_succeeds}.db"
            ),
        ),
        model_client=MockModelClient(),
        tool_registry=registry,
    )
    repository = application.state.repository
    # The approval decision and task finalization now land in one
    # transaction; inject the failure there.  The idempotency
    # operation is already finished at that point, so the retry must
    # repair the executing approval from the recorded operation
    # outcome without re-executing the tool.
    original_finish = repository.finish_approval_and_finalize
    attempts = {"count": 0}

    def flaky_finish(approval_id, **kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise PersistenceError("injected finalization failure")
        return original_finish(approval_id, **kwargs)

    repository.finish_approval_and_finalize = flaky_finish

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete record-finalize"},
        ).json()
        first = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        stuck_task = client.get(f"/tasks/{pending['task_id']}").json()
        retried = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        repeated = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )
        task = client.get(f"/tasks/{pending['task_id']}").json()
        conversation = client.get(
            f"/conversations/{pending['conversation_id']}"
        ).json()

    assert first.status_code == 503
    assert stuck_task["status"] == "awaiting_approval"
    assert calls == ["record-finalize"]
    assert retried.status_code == 200
    assert repeated.status_code == 200
    if tool_succeeds:
        assert retried.json()["approval"]["status"] == "approved"
        assert task["status"] == "completed"
        assert [step["status"] for step in task["steps"]] == [
            "pending_approval",
            "completed",
        ]
        assert [
            message["role"] for message in conversation["messages"]
        ] == ["user", "assistant"]
    else:
        assert retried.json()["approval"]["status"] == "failed"
        assert retried.json()["approval"]["error_code"] == (
            "TOOL_EXECUTION_FAILED"
        )
        assert task["status"] == "failed"
        assert task["error_code"] == "TOOL_EXECUTION_FAILED"
        assert [
            message["role"] for message in conversation["messages"]
        ] == ["user"]


def test_pending_approval_survives_restart_and_can_then_execute(tmp_path):
    calls: list[str] = []
    database = str(tmp_path / "restart-approval.db")
    with TestClient(make_client(tmp_path, calls, database)) as first:
        run = first.post(
            "/agent",
            json={"text": "delete record-restart"},
        ).json()
        assert calls == []

    with TestClient(make_client(tmp_path, calls, database)) as restarted:
        approved = restarted.post(
            f"/approvals/{run['approval_id']}/approve"
        )

    assert approved.status_code == 200
    assert approved.json()["approval"]["status"] == "approved"
    assert calls == ["record-restart"]


def test_missing_approval_returns_uniform_404(tmp_path):
    with TestClient(make_client(tmp_path, [])) as client:
        response = client.get(
            "/approvals/missing",
            headers={"X-Request-ID": "missing-approval"},
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "APPROVAL_NOT_FOUND"
    assert response.json()["error"]["request_id"] == "missing-approval"


def test_stream_stops_at_approval_and_persists_pending_action(tmp_path):
    calls: list[str] = []
    with TestClient(make_client(tmp_path, calls)) as client:
        response = client.post(
            "/agent/stream",
            json={"text": "delete record-stream"},
        )
        done = json.loads(response.text.strip().split("\n\n")[-1].split("data: ", 1)[1])
        task = client.get(f"/tasks/{done['task_id']}").json()
        assert calls == []
        approved = client.post(
            f"/approvals/{done['approval_id']}/approve"
        )

    assert done["ok"] is True
    assert done["status"] == "approval_required"
    assert task["status"] == "awaiting_approval"
    assert approved.json()["approval"]["status"] == "approved"
    assert calls == ["record-stream"]


def test_week5_database_is_migrated_without_losing_tasks(tmp_path):
    database = tmp_path / "legacy.db"
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE agent_tasks (
            id TEXT PRIMARY KEY,
            conversation_id TEXT NOT NULL,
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
        INSERT INTO conversations
        VALUES ('conv-1', 'Legacy', '2026-12-19T00:00:00+00:00',
                '2026-12-19T00:00:00+00:00');
        INSERT INTO agent_tasks
        VALUES ('task-1', 'conv-1', 'req-1', 'completed', 'hello', 'world',
                NULL, NULL, '[]', '{}', 1, '2026-12-19T00:00:00+00:00',
                '2026-12-19T00:00:01+00:00', '2026-12-19T00:00:00+00:00',
                '2026-12-19T00:00:01+00:00');
        """
    )
    connection.commit()
    connection.close()

    repository = SQLiteRepository(database)
    restored = repository.get_task("task-1")

    assert restored is not None
    assert restored.status == "completed"
    assert repository.list_approvals("task-1") == []
    repository.close()


class StrictDeleteArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, pattern=r"^[A-Za-z0-9._-]+$")


def strict_approval_registry(calls: list[str]) -> ToolRegistry:
    registry = ToolRegistry()

    def delete(record_id: str) -> str:
        calls.append(record_id)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete a record after approval.",
            arguments_model=StrictDeleteArguments,
            handler=delete,
            requires_approval=True,
            side_effect=True,
        )
    )
    return registry


class NormalizingDeleteArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    count: int
    mode: str = "safe"

    @field_validator("record_id")
    @classmethod
    def strip_record_id(cls, value: str) -> str:
        return value.strip()


def test_parked_approval_stores_and_executes_validated_values(tmp_path):
    calls: list[dict] = []

    def delete(record_id: str, count: int, mode: str) -> str:
        calls.append(
            {"record_id": record_id, "count": count, "mode": mode}
        )
        return json.dumps({"deleted": True})

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete records after approval.",
            arguments_model=NormalizingDeleteArguments,
            handler=delete,
            requires_approval=True,
            side_effect=True,
        )
    )

    class NormalizingModel(MockModelClient):
        async def generate(self, messages, tools=None):
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="normalize-1",
                        name="delete_record",
                        arguments={
                            "record_id": " record-7 ",
                            "count": "2",
                        },
                    )
                ]
            )

    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "validated-approval.db"),
        ),
        model_client=NormalizingModel(),
        tool_registry=registry,
    )
    expected = {"record_id": "record-7", "count": 2, "mode": "safe"}

    with TestClient(application) as client:
        pending = client.post(
            "/agent",
            json={"text": "delete record-7 twice"},
        ).json()
        task = client.get(f"/tasks/{pending['task_id']}").json()
        approval = client.get(
            f"/approvals/{pending['approval_id']}"
        ).json()
        approved = client.post(
            f"/approvals/{pending['approval_id']}/approve"
        )

    assert pending["pending_action"] == {
        "tool": "delete_record",
        "arguments": expected,
    }
    assert task["steps"][0]["arguments"] == expected
    assert approval["arguments"] == expected
    assert approved.status_code == 200
    assert calls == [expected]


@pytest.mark.parametrize(
    "arguments",
    [
        {},
        {"record_id": ""},
        {"record_id": "bad id!"},
        {"record_id": 123},
        {"record_id": "record-1", "extra": True},
    ],
)
def test_invalid_approval_arguments_fail_without_parking(arguments):
    calls: list[str] = []
    seen_tool_messages: list[str] = []

    class InvalidThenAnswerModel(MockModelClient):
        def __init__(self):
            self.responses = [
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="bad-1",
                            name="delete_record",
                            arguments=arguments,
                        )
                    ]
                ),
                ModelResponse(content="I need a valid record id."),
            ]

        async def generate(self, messages, tools=None):
            seen_tool_messages.extend(
                message.content
                for message in messages
                if message.role == "tool"
            )
            return self.responses.pop(0)

    loop = AgentLoop(
        InvalidThenAnswerModel(),
        strict_approval_registry(calls),
        max_steps=3,
    )
    result = asyncio.run(loop.run("delete something"))

    assert calls == []
    assert result.stopped_reason == "completed"
    assert result.model_calls == 2
    assert [step.status for step in result.steps] == ["failed"]
    assert result.steps[0].error_code == "TOOL_ARGUMENTS_INVALID"
    assert any(
        "TOOL_ARGUMENTS_INVALID" in content
        for content in seen_tool_messages
    )


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_invalid_approval_arguments_create_no_approval_until_corrected(
    tmp_path,
    stream,
    orchestrator,
):
    calls: list[str] = []

    class InvalidThenValidModel(MockModelClient):
        def __init__(self):
            self.responses = [
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="bad-1",
                            name="delete_record",
                            arguments={"record_id": "bad id!"},
                        )
                    ]
                ),
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="good-1",
                            name="delete_record",
                            arguments={"record_id": "record-fixed"},
                        )
                    ]
                ),
            ]

        async def generate(self, messages, tools=None):
            return self.responses.pop(0)

    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(
                tmp_path / f"invalid-approval-{stream}-{orchestrator}.db"
            ),
            orchestrator=orchestrator,
        ),
        model_client=InvalidThenValidModel(),
        tool_registry=strict_approval_registry(calls),
    )

    with TestClient(application) as client:
        if stream:
            response = client.post(
                "/agent/stream",
                json={"text": "delete a record"},
            )
            done = json.loads(
                response.text.strip().split("\n\n")[-1].split("data: ", 1)[1]
            )
            assert response.status_code == 200
            assert done["status"] == "approval_required"
            approval_id = done["approval_id"]
            task_id = done["task_id"]
        else:
            response = client.post(
                "/agent",
                json={"text": "delete a record"},
            )
            assert response.status_code == 200
            body = response.json()
            assert body["status"] == "approval_required"
            assert body["pending_action"] == {
                "tool": "delete_record",
                "arguments": {"record_id": "record-fixed"},
            }
            approval_id = body["approval_id"]
            task_id = body["task_id"]

        task = client.get(f"/tasks/{task_id}").json()
        approvals = application.state.repository.list_approvals(task_id)

    assert calls == []
    assert [step["status"] for step in task["steps"]] == [
        "failed",
        "pending_approval",
    ]
    assert task["steps"][0]["error_code"] == "TOOL_ARGUMENTS_INVALID"
    assert len(approvals) == 1
    assert approvals[0].id == approval_id
    assert approvals[0].arguments == {"record_id": "record-fixed"}
