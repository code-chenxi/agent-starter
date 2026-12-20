import asyncio
import json
import logging
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.loop import AgentLoop
from app.agent.runtime import AgentModelCallError
from app.agent.service import AgentService
from app.api.sse import parse_sse
from app.core.config import Settings
from app.frameworks.langgraph_adapter import LangGraphAgent
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ToolCall,
    ToolSchema,
)
from app.tools.registry import ToolRegistry, ToolSpec, build_default_registry


def run(coroutine):
    return asyncio.run(coroutine)


async def collect_stream(stream):
    return [event async for event in stream]


@dataclass
class ScriptedModel(ModelClient):
    responses: list[ModelResponse | Exception]
    mode: str = "mock"
    requests: list[list[Message]] = field(default_factory=list)

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.requests.append(list(messages))
        outcome = self.responses.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def calculator_calls(count: int, prefix: str = "call") -> ModelResponse:
    return ModelResponse(
        tool_calls=[
            ToolCall(
                id=f"{prefix}-{index}",
                name="calculator",
                arguments={"expr": f"{index}+1"},
            )
            for index in range(count)
        ]
    )


def make_runner(kind: str, model: ScriptedModel, registry, **kwargs):
    if kind == "manual":
        return AgentLoop(model, registry, **kwargs)
    return LangGraphAgent(model, registry, **kwargs)


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_turn_executes_only_first_n_tool_calls(kind):
    model = ScriptedModel(
        [calculator_calls(10), ModelResponse(content="done")]
    )
    runner = make_runner(
        kind,
        model,
        build_default_registry(),
        max_tool_calls_per_turn=3,
    )

    result = run(runner.run("calculate a lot"))

    assert result.stopped_reason == "completed"
    assert [step.tool_call_id for step in result.steps] == [
        "call-0",
        "call-1",
        "call-2",
    ]
    assert all(step.status == "completed" for step in result.steps)
    assert result.truncated_tool_calls == 7

    second_request = model.requests[1]
    assistant = next(
        message for message in second_request if message.role == "assistant"
    )
    assert [call.id for call in assistant.tool_calls] == [
        "call-0",
        "call-1",
        "call-2",
    ]
    tool_messages = [
        message for message in second_request if message.role == "tool"
    ]
    assert len(tool_messages) == 3
    notice = second_request[-1]
    assert notice.role == "user"
    assert "requested 10 tool calls" in (notice.content or "")
    assert "per-turn limit of 3" in (notice.content or "")
    assert "7 tool call(s) were dropped" in (notice.content or "")


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_default_cap_bounds_a_fifty_call_turn(kind):
    model = ScriptedModel(
        [calculator_calls(50), ModelResponse(content="done")]
    )
    runner = make_runner(kind, model, build_default_registry())

    result = run(runner.run("calculate a lot"))

    assert len(result.steps) == 8
    assert result.truncated_tool_calls == 42
    assert result.stopped_reason == "completed"


class EchoArguments(BaseModel):
    text: str


class DeleteArguments(BaseModel):
    record_id: str


def approval_registry(deleted: list[str]) -> ToolRegistry:
    registry = ToolRegistry()

    def echo(text: str) -> str:
        return text

    def delete_record(record_id: str) -> str:
        deleted.append(record_id)
        return record_id

    registry.register(
        ToolSpec(
            name="echo",
            description="Echo text.",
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


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_approval_calls_beyond_cap_are_dropped_not_executed(kind):
    deleted: list[str] = []
    calls = [
        ToolCall(id="echo-1", name="echo", arguments={"text": "a"}),
        ToolCall(id="echo-2", name="echo", arguments={"text": "b"}),
        *[
            ToolCall(
                id=f"delete-{index}",
                name="delete_record",
                arguments={"record_id": f"record-{index}"},
            )
            for index in range(3)
        ],
    ]
    model = ScriptedModel(
        [ModelResponse(tool_calls=calls), ModelResponse(content="done")]
    )
    runner = make_runner(
        kind,
        model,
        approval_registry(deleted),
        max_tool_calls_per_turn=2,
    )

    result = run(runner.run("echo then delete"))

    assert result.stopped_reason == "completed"
    assert [step.tool for step in result.steps] == ["echo", "echo"]
    assert result.truncated_tool_calls == 3
    assert deleted == []


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_approval_call_within_cap_still_pauses_run(kind):
    deleted: list[str] = []
    calls = [
        ToolCall(id="echo-1", name="echo", arguments={"text": "a"}),
        ToolCall(
            id="delete-1",
            name="delete_record",
            arguments={"record_id": "record-1"},
        ),
        ToolCall(id="echo-2", name="echo", arguments={"text": "b"}),
        ToolCall(id="echo-3", name="echo", arguments={"text": "c"}),
    ]
    model = ScriptedModel([ModelResponse(tool_calls=calls)])
    runner = make_runner(
        kind,
        model,
        approval_registry(deleted),
        max_tool_calls_per_turn=2,
    )

    result = run(runner.run("echo then delete"))

    assert result.stopped_reason == "approval_required"
    assert [step.status for step in result.steps] == [
        "completed",
        "pending_approval",
    ]
    assert result.truncated_tool_calls == 2
    assert deleted == []


def test_truncated_count_accumulates_across_turns():
    model = ScriptedModel(
        [
            calculator_calls(3, prefix="first"),
            calculator_calls(4, prefix="second"),
            ModelResponse(content="done"),
        ]
    )
    loop = AgentLoop(
        model,
        build_default_registry(),
        max_tool_calls_per_turn=2,
    )

    result = run(loop.run("calculate in two turns"))

    assert len(result.steps) == 4
    assert result.truncated_tool_calls == 3
    assert result.model_calls == 3


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_emits_only_kept_tool_calls(orchestrator):
    model = ScriptedModel(
        [calculator_calls(5), ModelResponse(content="done")]
    )
    service = AgentService(
        model,
        build_default_registry(),
        max_tool_calls_per_turn=2,
        orchestrator=orchestrator,
    )

    events = run(collect_stream(service.stream("calculate a lot")))

    tool_call_events = [event for event in events if event.type == "tool_call"]
    assert [event.data["tool_call_id"] for event in tool_call_events] == [
        "call-0",
        "call-1",
    ]
    assert events[0].data["max_tool_calls_per_turn"] == 2
    done = events[-1]
    assert done.data["ok"] is True
    assert done.data["result"]["truncated_tool_calls"] == 3
    assert len(done.data["result"]["steps"]) == 2


def test_truncation_is_logged_with_counts(caplog):
    caplog.set_level(logging.INFO, logger="app.agent.loop")
    model = ScriptedModel(
        [calculator_calls(5), ModelResponse(content="done")]
    )
    loop = AgentLoop(
        model,
        build_default_registry(),
        max_tool_calls_per_turn=2,
    )

    run(loop.run("calculate a lot", request_id="cap-request"))

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.agent.loop"
    ]
    truncated = next(
        event
        for event in events
        if event["event"] == "agent.tool_calls.truncated"
    )
    assert truncated["request_id"] == "cap-request"
    assert truncated["requested"] == 5
    assert truncated["limit"] == 2
    assert truncated["dropped"] == 3


def test_service_response_reports_truncated_tool_calls():
    model = ScriptedModel(
        [calculator_calls(4), ModelResponse(content="done")]
    )
    service = AgentService(
        model,
        build_default_registry(),
        max_tool_calls_per_turn=1,
    )

    result = run(service.run("calculate a lot"))

    payload = service.to_response(result)
    assert payload["truncated_tool_calls"] == 3
    assert len(payload["steps"]) == 1


@pytest.mark.parametrize("invalid", [0, 33, True, 2.5])
def test_invalid_cap_fails_fast(invalid):
    model = ScriptedModel([])
    registry = build_default_registry()

    with pytest.raises(ValueError, match="max_tool_calls_per_turn"):
        AgentLoop(model, registry, max_tool_calls_per_turn=invalid)
    with pytest.raises(ValueError, match="max_tool_calls_per_turn"):
        LangGraphAgent(model, registry, max_tool_calls_per_turn=invalid)
    with pytest.raises(ValueError, match="max_tool_calls_per_turn"):
        AgentService(model, registry, max_tool_calls_per_turn=invalid)


def test_settings_cap_default_and_environment_parsing():
    assert Settings.from_env({}).max_tool_calls_per_turn == 8
    assert (
        Settings.from_env(
            {"AGENT_MAX_TOOL_CALLS_PER_TURN": "5"}
        ).max_tool_calls_per_turn
        == 5
    )


def make_api_client(tmp_path, model: ScriptedModel) -> TestClient:
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            max_tool_calls_per_turn=2,
        ),
        model_client=model,
        tool_registry=build_default_registry(),
    )
    return TestClient(application)


def test_agent_endpoint_applies_configured_cap(tmp_path):
    model = ScriptedModel(
        [calculator_calls(5), ModelResponse(content="done")]
    )

    with make_api_client(tmp_path, model) as client:
        response = client.post("/agent", json={"text": "calculate a lot"})

    assert response.status_code == 200
    body = response.json()
    assert len(body["steps"]) == 2
    assert body["truncated_tool_calls"] == 3


def test_agent_stream_endpoint_applies_configured_cap(tmp_path):
    model = ScriptedModel(
        [calculator_calls(5), ModelResponse(content="done")]
    )

    with make_api_client(tmp_path, model) as client:
        response = client.post(
            "/agent/stream", json={"text": "calculate a lot"}
        )

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert [name for name, _ in events].count("tool_call") == 2
    done = next(data for name, data in events if name == "done")
    assert done["result"]["truncated_tool_calls"] == 3


def test_truncated_count_survives_a_later_model_failure():
    model = ScriptedModel(
        [calculator_calls(3), ModelTimeoutError("late timeout")]
    )
    service = AgentService(
        model,
        build_default_registry(),
        max_tool_calls_per_turn=2,
    )

    with pytest.raises(AgentModelCallError) as excinfo:
        run(service.run_for_execution("calculate then fail"))

    assert excinfo.value.result.truncated_tool_calls == 1
    assert len(excinfo.value.result.steps) == 2
