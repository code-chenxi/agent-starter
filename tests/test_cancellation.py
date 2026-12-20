import asyncio
import logging

import pytest

from app.agent.execution import AgentExecutionStore
from app.agent.service import AgentService
from app.api.streaming import stream_with_disconnect
from app.core.config import Settings
from app.main import create_app
from app.models.base import Message, ModelClient, ModelResponse, ToolSchema
from app.models.mock import MockModelClient
from app.observability.tracing import CostPolicy, build_task_trace


class BlockingModel(ModelClient):
    mode = "mock"

    def __init__(self) -> None:
        self.entered = asyncio.Event()
        self.cancelled = asyncio.Event()
        self.calls = 0

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        del messages, tools
        self.calls += 1
        self.entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            self.cancelled.set()
            raise


class DisconnectingRequest:
    def __init__(self) -> None:
        self.disconnected = False

    async def is_disconnected(self) -> bool:
        return self.disconnected


def make_execution(
    orchestrator: str,
    model: BlockingModel,
) -> tuple[AgentExecutionStore, object]:
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            orchestrator=orchestrator,
        ),
        model_client=model,
    )
    repository = application.state.repository
    service = AgentService(
        model,
        application.state.tool_registry,
        orchestrator=orchestrator,
    )
    return AgentExecutionStore(service, repository), repository


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_cancellation_stops_model_work_and_persists_disconnect(
    orchestrator,
    caplog,
):
    caplog.set_level(logging.INFO)

    async def exercise():
        model = BlockingModel()
        store, repository = make_execution(orchestrator, model)
        before = set(asyncio.all_tasks())
        context = store.prepare("block forever", "cancel-stream")
        events = store.stream(context, "block forever", "cancel-stream")

        status = await events.__anext__()
        assert status.type == "status"
        pending = asyncio.create_task(events.__anext__())
        async with asyncio.timeout(1):
            await model.entered.wait()
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        await events.aclose()
        await asyncio.sleep(0)

        remaining = set(asyncio.all_tasks()) - before
        assert not remaining
        return model, repository.get_task(context.task_id)

    model, task = asyncio.run(exercise())

    assert model.calls == 1
    assert model.cancelled.is_set()
    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "CLIENT_DISCONNECTED"
    assert "agent.run.cancelled" in caplog.text


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_sse_disconnect_cancels_producer_for_both_orchestrators(orchestrator):
    async def exercise():
        model = BlockingModel()
        store, repository = make_execution(orchestrator, model)
        context = store.prepare("disconnect me", "sse-disconnect")
        request = DisconnectingRequest()
        stream = stream_with_disconnect(
            store.stream(context, "disconnect me", "sse-disconnect"),
            request,
            request_id="sse-disconnect",
            poll_interval=0.01,
        )

        first_frame = await stream.__anext__()
        assert first_frame.startswith("event: status\n")
        async with asyncio.timeout(1):
            await model.entered.wait()
        request.disconnected = True
        with pytest.raises(StopAsyncIteration):
            await stream.__anext__()
        return model, repository.get_task(context.task_id)

    model, task = asyncio.run(exercise())

    assert model.calls == 1
    assert model.cancelled.is_set()
    assert task is not None
    assert task.error_code == "CLIENT_DISCONNECTED"


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_aclose_after_status_persists_disconnect(orchestrator):
    """Closing the generator directly raises GeneratorExit, not
    CancelledError; the task must not be left running."""

    async def exercise():
        model = BlockingModel()
        store, repository = make_execution(orchestrator, model)
        context = store.prepare("block forever", "aclose-stream")
        events = store.stream(context, "block forever", "aclose-stream")

        status = await events.__anext__()
        assert status.type == "status"
        await events.aclose()
        await asyncio.sleep(0)
        return repository.get_task(context.task_id)

    task = asyncio.run(exercise())

    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "CLIENT_DISCONNECTED"


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_aclose_after_approval_done_keeps_awaiting_approval(
    orchestrator,
):
    """Closing after the approval-required done event is a normal
    end-of-stream and must not fail the parked task."""

    async def exercise():
        store, repository = make_execution(orchestrator, MockModelClient())
        context = store.prepare("delete record-42", "aclose-approval")
        events = store.stream(context, "delete record-42", "aclose-approval")

        done = None
        async for event in events:
            if event.type == "done":
                done = event
                break
        assert done is not None
        assert done.data["status"] == "approval_required"
        await events.aclose()
        await asyncio.sleep(0)
        return context, repository.get_task(context.task_id), repository

    context, task, repository = asyncio.run(exercise())

    assert task is not None
    assert task.status == "awaiting_approval"
    assert task.error_code is None
    assert context.approval_id is not None
    approval = repository.get_approval(context.approval_id)
    assert approval is not None
    assert approval.status == "pending"


@pytest.mark.parametrize(
    ("error_code", "failure_class"),
    [
        ("MODEL_PROVIDER_UNAVAILABLE", "model_provider"),
        ("TOOL_TIMEOUT", "tool_timeout"),
        ("TOOL_OPERATION_OUTCOME_UNKNOWN", "tool_timeout"),
        ("CLIENT_DISCONNECTED", "client_disconnected"),
    ],
)
def test_retry_timeout_and_cancellation_have_distinct_failure_classes(
    error_code,
    failure_class,
):
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:")
    )
    repository = application.state.repository
    conversation = repository.create_conversation(error_code)
    task = repository.create_task(conversation.id, "failure", error_code)
    repository.mark_task_running(task.id)
    failed = repository.fail_task(
        task.id,
        error_code=error_code,
        error_message="public failure",
    )

    trace = build_task_trace(
        failed,
        CostPolicy(prompt_per_million=0.5, completion_per_million=1.5),
    )

    assert trace.failure_code == error_code
    assert trace.failure_class == failure_class
