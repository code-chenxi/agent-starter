import asyncio
import hashlib
import json
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.execution import AgentExecutionStore
from app.agent.loop import AgentLoop
from app.agent.runtime import serialize_arguments, summarize_arguments
from app.agent.service import AgentService
from app.approvals import ApprovalService
from app.core.config import Settings
from app.frameworks.langgraph_adapter import LangGraphAgent
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ToolCall,
    ToolSchema,
)
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec

LIMIT = 512
HUGE = "x" * 1_000_000


def run(coroutine):
    return asyncio.run(coroutine)


async def collect_stream(stream):
    return [event async for event in stream]


@dataclass
class ScriptedModel(ModelClient):
    responses: list[ModelResponse]
    mode: str = "mock"
    requests: list[list[Message]] = field(default_factory=list)

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.requests.append(list(messages))
        return self.responses.pop(0)


class EchoArguments(BaseModel):
    text: str


class DeleteArguments(BaseModel):
    record_id: str


def make_registry(
    echoed: list[str] | None = None,
    deleted: list[str] | None = None,
) -> ToolRegistry:
    registry = ToolRegistry()

    def echo(text: str) -> str:
        if echoed is not None:
            echoed.append(text)
        return str(len(text))

    def delete_record(record_id: str) -> str:
        if deleted is not None:
            deleted.append(record_id)
        return f"deleted {len(record_id)}"

    registry.register(
        ToolSpec(
            name="echo",
            description="Echo the text length.",
            arguments_model=EchoArguments,
            handler=echo,
        )
    )
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete a record after approval.",
            arguments_model=DeleteArguments,
            handler=delete_record,
            requires_approval=True,
            side_effect=True,
        )
    )
    return registry


def make_runner(kind: str, model: ScriptedModel, registry):
    if kind == "manual":
        return AgentLoop(
            model, registry, max_tool_argument_chars=LIMIT
        )
    return LangGraphAgent(
        model, registry, max_tool_argument_chars=LIMIT
    )


def assert_summary(arguments: dict, original_min: int = 1_000_000):
    assert arguments["__truncated__"] is True
    assert arguments["original_chars"] >= original_min
    assert arguments["limit_chars"] == LIMIT
    assert len(serialize_arguments(arguments)) <= LIMIT
    assert HUGE not in serialize_arguments(arguments)


def test_summarize_arguments_bounds_and_marks():
    small = {"text": "hi"}
    recorded, original = summarize_arguments(small, LIMIT)
    assert recorded == small
    assert original is None

    recorded, original = summarize_arguments({"text": HUGE}, LIMIT)
    assert original is not None and original > 1_000_000
    assert_summary(recorded)
    assert recorded["argument_count"] == 1
    assert recorded["preview"].startswith('{"text":"xxxx')

    # Characters JSON must escape cannot re-expand the summary.
    recorded, _ = summarize_arguments(
        {"text": '"\\\n' * 100_000}, LIMIT
    )
    assert len(serialize_arguments(recorded)) <= LIMIT
    assert recorded["__truncated__"] is True

    # A huge key is bounded too; no raw keys are copied out.
    recorded, _ = summarize_arguments({HUGE: 1}, LIMIT)
    assert len(serialize_arguments(recorded)) <= LIMIT


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
@pytest.mark.parametrize(
    ("tool", "error_code"),
    [("nope", "TOOL_NOT_FOUND"), ("echo", "TOOL_ARGUMENTS_INVALID")],
)
def test_oversized_unknown_or_invalid_arguments_recorded_summarized(
    kind, tool, error_code
):
    echoed: list[str] = []
    arguments = (
        {"text": HUGE} if tool == "nope" else {"bogus": HUGE}
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call-1", name=tool, arguments=arguments)
                ]
            ),
            ModelResponse(content="done"),
        ]
    )
    runner = make_runner(kind, model, make_registry(echoed=echoed))

    events = run(collect_stream(runner.stream("call it")))

    done = events[-1]
    step = done.data["result"]["steps"][0]
    assert step["error_code"] == error_code
    assert_summary(step["arguments"])
    # The streamed tool_call event carries the same bounded copy.
    tool_call_event = next(
        event for event in events if event.type == "tool_call"
    )
    assert_summary(tool_call_event.data["arguments"])
    # History replayed to the model is bounded as well.
    assistant = next(
        message
        for message in model.requests[1]
        if message.role == "assistant"
    )
    assert assistant.tool_calls is not None
    assert_summary(assistant.tool_calls[0].arguments)
    assert echoed == []


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_valid_large_non_approval_arguments_execute_in_full(kind):
    echoed: list[str] = []
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": HUGE},
                    )
                ]
            ),
            ModelResponse(content="done"),
        ]
    )
    runner = make_runner(kind, model, make_registry(echoed=echoed))

    result = run(runner.run("echo huge"))

    # Execution integrity: the handler received every character.
    assert echoed == [HUGE]
    step = result.steps[0]
    assert step.status == "completed"
    assert step.result == "1000000"
    # Only the recorded copy is summarized.
    assert_summary(step.arguments)
    assistant = next(
        message
        for message in model.requests[1]
        if message.role == "assistant"
    )
    assert assistant.tool_calls is not None
    assert_summary(assistant.tool_calls[0].arguments)


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_oversized_approval_arguments_fail_without_parking(kind):
    deleted: list[str] = []
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="delete-1",
                        name="delete_record",
                        arguments={"record_id": HUGE},
                    )
                ]
            ),
            ModelResponse(content="too large, noted"),
        ]
    )
    runner = make_runner(kind, model, make_registry(deleted=deleted))

    result = run(runner.run("delete huge"))

    assert result.stopped_reason == "completed"
    step = result.steps[0]
    assert step.status == "failed"
    assert step.error_code == "TOOL_ARGUMENTS_TOO_LARGE"
    assert_summary(step.arguments)
    assert deleted == []
    # Feedback tells the model the limit so it can shrink and retry.
    tool_message = next(
        message
        for message in model.requests[1]
        if message.role == "tool"
    )
    assert "TOOL_ARGUMENTS_TOO_LARGE" in (tool_message.content or "")
    assert str(LIMIT) in (tool_message.content or "")


def test_oversized_approval_arguments_create_no_approval(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    service = AgentService(
        ScriptedModel(
            [
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="delete-1",
                            name="delete_record",
                            arguments={"record_id": HUGE},
                        )
                    ]
                ),
                ModelResponse(content="noted"),
            ]
        ),
        make_registry(),
        max_tool_argument_chars=LIMIT,
    )
    execution = AgentExecutionStore(service, repository)
    context = execution.prepare("delete huge", "request-1")

    result = run(execution.run(context, "delete huge", "request-1"))

    assert context.approval_id is None
    assert repository.list_approvals(context.task_id) == []
    task = repository.get_task(context.task_id)
    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "TOOL_ARGUMENTS_TOO_LARGE"
    assert_summary(task.steps[0]["arguments"])
    assert len(json.dumps(task.steps)) < 2_000
    assert result.steps[0].error_code == "TOOL_ARGUMENTS_TOO_LARGE"


def test_under_limit_approval_executes_exact_arguments(tmp_path):
    deleted: list[str] = []
    record_id = "r" * 400
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="delete-1",
                        name="delete_record",
                        arguments={"record_id": record_id},
                    )
                ]
            )
        ]
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            max_tool_argument_chars=LIMIT,
        ),
        model_client=model,
        tool_registry=make_registry(deleted=deleted),
    )

    with TestClient(application) as client:
        first = client.post("/agent", json={"text": "delete it"})
        assert first.status_code == 200
        body = first.json()
        # Parked arguments are complete, exactly as approved.
        assert body["pending_action"]["arguments"] == {
            "record_id": record_id
        }
        approved = client.post(
            f"/approvals/{body['approval_id']}/approve"
        )
        assert approved.status_code == 200
        task = client.get(f"/tasks/{body['task_id']}").json()

    assert deleted == [record_id]
    completed = [
        step for step in task["steps"] if step["status"] == "completed"
    ]
    assert completed[0]["arguments"] == {"record_id": record_id}


def test_legacy_oversized_approval_executes_exactly_but_records_summary(
    tmp_path,
):
    # An approval parked before the limit existed (or written
    # directly) must still execute its complete arguments; only
    # the recorded step and idempotency copies are summarized.
    deleted: list[str] = []
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    conversation = repository.create_conversation("legacy")
    task = repository.create_task(
        conversation.id, "delete huge", "request-legacy"
    )
    repository.mark_task_running(task.id)
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id="delete-1",
        tool_name="delete_record",
        arguments={"record_id": HUGE},
        steps=[],
        usage={},
        model_calls=1,
    )
    service = ApprovalService(
        repository,
        make_registry(deleted=deleted),
        max_tool_argument_chars=LIMIT,
    )

    approved, final_task = run(service.approve(approval.id))

    assert deleted == [HUGE]
    assert approved.arguments == {"record_id": HUGE}
    assert final_task is not None
    assert final_task.status == "completed"
    assert_summary(final_task.steps[-1]["arguments"])
    canonical = json.dumps(
        {"record_id": HUGE}, sort_keys=True, separators=(",", ":")
    )
    operation_key = (
        "delete_record:"
        + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    )
    operation = repository.get_tool_operation(operation_key)
    assert operation is not None
    assert len(operation.arguments_json) <= LIMIT
    assert json.loads(operation.arguments_json)["__truncated__"] is True


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_dropped_call_arguments_recorded_summarized(kind):
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="delete-1",
                        name="delete_record",
                        arguments={"record_id": "record-1"},
                    ),
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": HUGE},
                    ),
                ]
            )
        ]
    )
    runner = make_runner(kind, model, make_registry())

    result = run(runner.run("delete then echo"))

    assert result.stopped_reason == "approval_required"
    dropped = result.steps[-1]
    assert dropped.status == "cancelled"
    assert_summary(dropped.arguments)
    # The parked call keeps its complete under-limit arguments.
    assert result.steps[0].arguments == {"record_id": "record-1"}


@pytest.mark.parametrize("invalid", [511, 1_000_001, True, 2.5])
def test_invalid_limit_fails_fast(invalid, tmp_path):
    model = ScriptedModel([])
    registry = make_registry()

    with pytest.raises(ValueError, match="max_tool_argument_chars"):
        AgentLoop(model, registry, max_tool_argument_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_argument_chars"):
        LangGraphAgent(model, registry, max_tool_argument_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_argument_chars"):
        AgentService(model, registry, max_tool_argument_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_argument_chars"):
        ApprovalService(
            SQLiteRepository(str(tmp_path / "agent.db")),
            registry,
            max_tool_argument_chars=invalid,
        )
    with pytest.raises(ValueError, match="max_tool_argument_chars"):
        Settings(max_tool_argument_chars=invalid)


def test_settings_limit_default_and_environment_parsing():
    assert Settings.from_env({}).max_tool_argument_chars == 20_000
    assert (
        Settings.from_env(
            {"AGENT_MAX_TOOL_ARGUMENT_CHARS": "4096"}
        ).max_tool_argument_chars
        == 4096
    )
    with pytest.raises(
        ValueError, match="AGENT_MAX_TOOL_ARGUMENT_CHARS"
    ):
        Settings.from_env({"AGENT_MAX_TOOL_ARGUMENT_CHARS": "100"})
