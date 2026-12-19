import asyncio
import json
import logging
from dataclasses import dataclass, field

import pytest
from pydantic import BaseModel, ValidationError

from app.agent.loop import AgentLoop
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.tools.registry import ToolRegistry, ToolSpec, build_default_registry


def run(coroutine):
    return asyncio.run(coroutine)


@dataclass
class ScriptedModel(ModelClient):
    responses: list[ModelResponse]
    mode: str = "mock"
    requests: list[tuple[list[Message], list[ToolSchema]]] = field(
        default_factory=list
    )

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.requests.append((list(messages), list(tools or [])))
        return self.responses.pop(0)


def test_loop_runs_sequential_tools_and_correlates_results():
    model = MockModelClient()
    registry = build_default_registry()
    loop = AgentLoop(model, registry, max_steps=4)

    result = run(loop.run("multi 23*4 -> plan review"))

    assert result.stopped_reason == "completed"
    assert result.tool_names == ["calculator", "make_todo"]
    assert result.steps[0].tool_call_id == "call_1"
    assert result.steps[1].tool_call_id == "call_2"
    assert "92" in result.content
    assert result.model_calls == 3


def test_loop_passes_tool_results_back_under_matching_call_id():
    calls = [
        ModelResponse(
            tool_calls=[
                ToolCall(id="calc-1", name="calculator", arguments={"expr": "6*7"})
            ]
        ),
        ModelResponse(
            tool_calls=[
                ToolCall(
                    id="todo-2",
                    name="make_todo",
                    arguments={"text": "Review 42"},
                )
            ]
        ),
        ModelResponse(content="Created the review todo from 42."),
    ]
    model = ScriptedModel(calls)
    loop = AgentLoop(model, build_default_registry())

    result = run(loop.run("calculate and create todo"))

    assert result.content == "Created the review todo from 42."
    second_messages = model.requests[1][0]
    assert second_messages[-1].role == "tool"
    assert second_messages[-1].tool_call_id == "calc-1"
    assert second_messages[-1].content == "42"
    third_messages = model.requests[2][0]
    assert third_messages[-1].tool_call_id == "todo-2"
    assert "Review 42" in (third_messages[-1].content or "")


def test_whitelist_rejects_tools_without_executing_them():
    class EmptyArguments(BaseModel):
        pass

    executed = []

    def tracked_action() -> str:
        executed.append("ran")
        return "ran"

    registry = build_default_registry()
    registry.register(
        ToolSpec(
            name="tracked_action",
            description="Tracks execution in tests.",
            arguments_model=EmptyArguments,
            handler=tracked_action,
        )
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="blocked-1",
                        name="tracked_action",
                        arguments={},
                    )
                ]
            ),
            ModelResponse(content="The requested tool is not allowed."),
        ]
    )
    loop = AgentLoop(
        model,
        registry,
        allowed_tools={"calculator"},
    )

    result = run(loop.run("create a todo"))

    assert result.steps[0].status == "rejected"
    assert result.steps[0].error_code == "TOOL_NOT_ALLOWED"
    assert executed == []
    assert [schema.name for schema in model.requests[0][1]] == ["calculator"]


def test_unknown_tool_is_recorded_without_crashing():
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="missing-1", name="missing", arguments={})
                ]
            ),
            ModelResponse(content="Recovered from the unknown tool."),
        ]
    )
    loop = AgentLoop(model, build_default_registry())

    result = run(loop.run("use a missing tool"))

    assert result.steps[0].status == "rejected"
    assert result.steps[0].error_code == "TOOL_NOT_FOUND"
    assert result.content == "Recovered from the unknown tool."


def test_loop_stops_at_maximum_model_steps():
    always_calls_tool = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call-1", name="calculator", arguments={"expr": "1+1"})
                ]
            ),
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call-2", name="calculator", arguments={"expr": "2+2"})
                ]
            ),
            ModelResponse(content="unused"),
        ]
    )
    loop = AgentLoop(
        always_calls_tool,
        build_default_registry(),
        max_steps=2,
    )

    result = run(loop.run("loop forever"))

    assert result.stopped_reason == "max_steps"
    assert result.content is None
    assert result.model_calls == 2
    assert len(result.steps) == 2


def test_loop_writes_structured_tool_and_run_logs(caplog):
    caplog.set_level(logging.INFO, logger="app.agent.loop")
    loop = AgentLoop(MockModelClient(), build_default_registry(), max_steps=4)

    result = run(loop.run("multi 6*7 -> log review", request_id="request-123"))

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.agent.loop"
    ]
    tool_events = [event for event in events if event["event"] == "agent.tool.executed"]
    finish_event = next(
        event for event in events if event["event"] == "agent.run.finished"
    )

    assert [event["step"] for event in tool_events] == [1, 2]
    assert [event["tool"] for event in tool_events] == ["calculator", "make_todo"]
    assert all(event["request_id"] == "request-123" for event in tool_events)
    assert all(event["status"] == "completed" for event in tool_events)
    assert all(event["duration_ms"] >= 0 for event in tool_events)
    assert tool_events[0]["argument_keys"] == ["expr"]
    assert finish_event["tool_steps"] == 2
    assert finish_event["request_id"] == result.request_id


def test_duplicate_tool_call_ids_are_rejected():
    with pytest.raises(ValidationError, match="unique"):
        ModelResponse(
            tool_calls=[
                ToolCall(id="same", name="calculator", arguments={"expr": "1+1"}),
                ToolCall(id="same", name="calculator", arguments={"expr": "2+2"}),
            ]
        )
