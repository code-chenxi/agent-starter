import asyncio
import json
import logging
from dataclasses import dataclass, field

import pytest
from pydantic import BaseModel

from app.agent.loop import AgentLoop
from app.frameworks.langgraph_adapter import LangGraphAgent
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.tools.registry import ToolRegistry, ToolSpec, build_default_registry


def run(coroutine):
    return asyncio.run(coroutine)


async def collect_stream(stream):
    return [event async for event in stream]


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
        outcome = self.responses.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_graph_exposes_explicit_model_tools_and_finalize_nodes():
    adapter = LangGraphAgent(MockModelClient(), build_default_registry())

    assert {"model", "tools", "finalize"}.issubset(adapter.graph.nodes)


def test_graph_matches_manual_loop_for_multistep_tool_calls():
    manual = run(
        AgentLoop(
            MockModelClient(),
            build_default_registry(),
            max_steps=4,
        ).run("multi 23*4 -> graph review")
    )
    adapter = LangGraphAgent(
        MockModelClient(),
        build_default_registry(),
        max_steps=4,
    )

    graph = run(adapter.run("multi 23*4 -> graph review"))

    assert graph.stopped_reason == manual.stopped_reason == "completed"
    assert graph.content == manual.content
    assert graph.tool_names == manual.tool_names == [
        "calculator",
        "make_todo",
    ]
    assert [step.tool_call_id for step in graph.steps] == [
        step.tool_call_id for step in manual.steps
    ]
    assert [step.status for step in graph.steps] == [
        step.status for step in manual.steps
    ]
    assert graph.model_calls == manual.model_calls == 3


def test_graph_preserves_tool_allow_list_and_error_steps():
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="blocked-1",
                        name="make_todo",
                        arguments={"text": "blocked"},
                    )
                ]
            ),
            ModelResponse(content="Recovered without the tool."),
        ]
    )
    adapter = LangGraphAgent(
        model,
        build_default_registry(),
        allowed_tools={"calculator"},
    )

    result = run(adapter.run("try a blocked tool"))

    assert result.steps[0].status == "rejected"
    assert result.steps[0].error_code == "TOOL_NOT_ALLOWED"
    assert [schema.name for schema in model.requests[0][1]] == ["calculator"]
    assert result.content == "Recovered without the tool."


def test_graph_pauses_for_approval_without_executing_tool():
    class DeleteArguments(BaseModel):
        record_id: str

    calls: list[str] = []
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete after approval.",
            arguments_model=DeleteArguments,
            handler=lambda record_id: calls.append(record_id) or "deleted",
            requires_approval=True,
        )
    )
    adapter = LangGraphAgent(MockModelClient(), registry, max_steps=3)

    result = run(adapter.run("delete record-9"))

    assert result.stopped_reason == "approval_required"
    assert result.steps[0].status == "pending_approval"
    assert calls == []


def test_graph_stops_at_maximum_model_steps():
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id=f"call-{number}",
                        name="calculator",
                        arguments={"expr": f"{number}+1"},
                    )
                ]
            )
            for number in range(1, 4)
        ]
    )
    adapter = LangGraphAgent(
        model,
        build_default_registry(),
        max_steps=2,
    )

    result = run(adapter.run("loop"))

    assert result.stopped_reason == "max_steps"
    assert result.model_calls == 2
    assert len(result.steps) == 2


def test_graph_stream_emits_correlated_events_and_final_result():
    adapter = LangGraphAgent(
        MockModelClient(),
        build_default_registry(),
        max_steps=4,
    )

    events = run(
        collect_stream(
            adapter.stream("multi 6*7 -> stream review", request_id="graph-1")
        )
    )

    assert events[0].type == "status"
    assert [event.type for event in events].count("tool_call") == 2
    assert [event.type for event in events].count("tool_result") == 2
    assert events[-1].type == "done"
    assert events[-1].data["ok"] is True
    assert events[-1].data["result"]["request_id"] == "graph-1"
    assert "".join(
        event.data["text"] for event in events if event.type == "token"
    ) == events[-1].data["result"]["content"]


def test_graph_records_tool_failure_without_crashing(caplog):
    caplog.set_level(
        logging.INFO,
        logger="app.frameworks.langgraph_adapter",
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="bad-calc",
                        name="calculator",
                        arguments={"expr": "1/0"},
                    )
                ]
            ),
            ModelResponse(content="Recovered after the failed tool."),
        ]
    )
    adapter = LangGraphAgent(model, build_default_registry())

    result = run(adapter.run("calculate 1/0"))

    assert result.steps[0].status == "failed"
    assert result.steps[0].error_code == "TOOL_EXECUTION_FAILED"
    records = []
    for record in caplog.records:
        if record.name != "app.frameworks.langgraph_adapter":
            continue
        try:
            records.append(json.loads(record.getMessage()))
        except json.JSONDecodeError:
            continue
    assert any(item.get("event") == "agent.run.finished" for item in records)


def test_run_preserves_original_model_error_after_partial_work():
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="graph-calc-before-error",
                        name="calculator",
                        arguments={"expr": "6*7"},
                    )
                ]
            ),
            ModelTimeoutError("late timeout"),
        ]
    )
    adapter = LangGraphAgent(model, build_default_registry(), max_steps=4)

    with pytest.raises(ModelTimeoutError):
        run(adapter.run("calculate then fail"))
