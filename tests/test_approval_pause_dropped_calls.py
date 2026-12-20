import asyncio
import json
import logging
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.loop import AgentLoop
from app.agent.runtime import APPROVAL_PAUSE_DROPPED_ERROR_CODE
from app.agent.service import AgentService
from app.api.sse import parse_sse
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
from app.tools.registry import ToolRegistry, ToolSpec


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


def approval_registry(
    deleted: list[str], echoed: list[str]
) -> ToolRegistry:
    registry = ToolRegistry()

    def echo(text: str) -> str:
        echoed.append(text)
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


def mixed_turn() -> ModelResponse:
    return ModelResponse(
        tool_calls=[
            ToolCall(
                id="delete-1",
                name="delete_record",
                arguments={"record_id": "record-1"},
            ),
            ToolCall(id="echo-1", name="echo", arguments={"text": "hi"}),
            ToolCall(
                id="delete-2",
                name="delete_record",
                arguments={"record_id": "record-2"},
            ),
        ]
    )


def make_runner(kind: str, model: ScriptedModel, registry):
    if kind == "manual":
        return AgentLoop(model, registry)
    return LangGraphAgent(model, registry)


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_calls_after_approval_pause_are_recorded_not_dropped(kind):
    deleted: list[str] = []
    echoed: list[str] = []
    model = ScriptedModel([mixed_turn()])
    runner = make_runner(
        kind, model, approval_registry(deleted, echoed)
    )

    result = run(runner.run("delete then echo then delete"))

    assert result.stopped_reason == "approval_required"
    assert [step.step for step in result.steps] == [1, 2, 3]
    assert [step.tool_call_id for step in result.steps] == [
        "delete-1",
        "echo-1",
        "delete-2",
    ]
    assert [step.status for step in result.steps] == [
        "pending_approval",
        "cancelled",
        "cancelled",
    ]
    for step in result.steps[1:]:
        assert step.error_code == APPROVAL_PAUSE_DROPPED_ERROR_CODE
        assert "paused for human approval" in (step.error_message or "")
        assert step.result is None
    assert result.dropped_tool_calls == 2
    assert result.truncated_tool_calls == 0
    # Neither the parked call nor the recorded leftovers executed.
    assert deleted == []
    assert echoed == []


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_calls_before_approval_pause_still_execute(kind):
    deleted: list[str] = []
    echoed: list[str] = []
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "first"},
                    ),
                    ToolCall(
                        id="delete-1",
                        name="delete_record",
                        arguments={"record_id": "record-1"},
                    ),
                    ToolCall(
                        id="echo-2",
                        name="echo",
                        arguments={"text": "second"},
                    ),
                ]
            )
        ]
    )
    runner = make_runner(
        kind, model, approval_registry(deleted, echoed)
    )

    result = run(runner.run("echo delete echo"))

    assert [step.status for step in result.steps] == [
        "completed",
        "pending_approval",
        "cancelled",
    ]
    assert result.dropped_tool_calls == 1
    assert echoed == ["first"]
    assert deleted == []


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_reports_dropped_calls(orchestrator):
    deleted: list[str] = []
    echoed: list[str] = []
    service = AgentService(
        ScriptedModel([mixed_turn()]),
        approval_registry(deleted, echoed),
        orchestrator=orchestrator,
    )

    events = run(collect_stream(service.stream("delete then echo")))

    assert [event.type for event in events].count("error") == 0
    tool_call_ids = [
        event.data["tool_call_id"]
        for event in events
        if event.type == "tool_call"
    ]
    assert tool_call_ids == ["delete-1", "echo-1", "delete-2"]
    step_statuses = [
        event.data["step"]["status"]
        for event in events
        if event.type == "tool_result"
    ]
    assert step_statuses == [
        "pending_approval",
        "cancelled",
        "cancelled",
    ]
    done = events[-1]
    assert done.data["ok"] is True
    assert done.data["status"] == "approval_required"
    assert done.data["result"]["dropped_tool_calls"] == 2
    assert len(done.data["result"]["steps"]) == 3


def test_service_response_reports_dropped_tool_calls():
    deleted: list[str] = []
    echoed: list[str] = []
    service = AgentService(
        ScriptedModel([mixed_turn()]),
        approval_registry(deleted, echoed),
    )

    result = run(service.run("delete then echo"))

    payload = service.to_response(result)
    assert payload["status"] == "approval_required"
    assert payload["dropped_tool_calls"] == 2
    assert [step["status"] for step in payload["steps"]] == [
        "pending_approval",
        "cancelled",
        "cancelled",
    ]


def test_drop_is_logged_with_counts_and_tools(caplog):
    deleted: list[str] = []
    echoed: list[str] = []
    caplog.set_level(logging.INFO, logger="app.agent.loop")
    loop = AgentLoop(
        ScriptedModel([mixed_turn()]),
        approval_registry(deleted, echoed),
    )

    run(loop.run("delete then echo", request_id="pause-request"))

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.agent.loop"
    ]
    dropped = next(
        event
        for event in events
        if event["event"] == "agent.tool_calls.dropped_approval_pause"
    )
    assert dropped["request_id"] == "pause-request"
    assert dropped["dropped"] == 2
    assert dropped["tools"] == ["echo", "delete_record"]


def test_dropped_steps_persist_through_approval(tmp_path):
    deleted: list[str] = []
    echoed: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
        ),
        model_client=ScriptedModel([mixed_turn()]),
        tool_registry=approval_registry(deleted, echoed),
    )

    with TestClient(application) as client:
        run_response = client.post(
            "/agent", json={"text": "delete then echo then delete"}
        )
        assert run_response.status_code == 200
        body = run_response.json()
        assert body["status"] == "approval_required"
        assert body["dropped_tool_calls"] == 2
        assert [step["status"] for step in body["steps"]] == [
            "pending_approval",
            "cancelled",
            "cancelled",
        ]
        approval_id = body["approval_id"]
        task_id = body["task_id"]

        approved = client.post(f"/approvals/{approval_id}/approve")
        assert approved.status_code == 200
        task = client.get(f"/tasks/{task_id}").json()

    # Only the approved call executed; the leftovers stay visible as
    # cancelled steps on the completed task instead of vanishing.
    assert deleted == ["record-1"]
    assert echoed == []
    assert task["status"] == "completed"
    assert [step["status"] for step in task["steps"]] == [
        "pending_approval",
        "cancelled",
        "cancelled",
        "completed",
    ]
    assert [
        step["error_code"]
        for step in task["steps"]
        if step["status"] == "cancelled"
    ] == [APPROVAL_PAUSE_DROPPED_ERROR_CODE] * 2


def test_stream_endpoint_reports_dropped_calls(tmp_path):
    deleted: list[str] = []
    echoed: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
        ),
        model_client=ScriptedModel([mixed_turn()]),
        tool_registry=approval_registry(deleted, echoed),
    )

    with TestClient(application) as client:
        response = client.post(
            "/agent/stream", json={"text": "delete then echo"}
        )

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert [name for name, _ in events].count("tool_call") == 3
    done = next(data for name, data in events if name == "done")
    assert done["status"] == "approval_required"
    assert done["result"]["dropped_tool_calls"] == 2
