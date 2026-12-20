import asyncio
import json
import logging
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.loop import AgentLoop
from app.agent.runtime import truncate_text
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


def huge_registry(deleted: list[str] | None = None) -> ToolRegistry:
    registry = ToolRegistry()

    def echo(text: str) -> str:
        return HUGE

    def delete_record(record_id: str) -> str:
        if deleted is not None:
            deleted.append(record_id)
        return HUGE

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


def make_runner(kind: str, model: ScriptedModel, registry):
    if kind == "manual":
        return AgentLoop(model, registry, max_tool_result_chars=LIMIT)
    return LangGraphAgent(model, registry, max_tool_result_chars=LIMIT)


def test_truncate_text_bounds_and_marks():
    assert truncate_text("short", LIMIT, label="tool result") == "short"
    exact = "y" * LIMIT
    assert truncate_text(exact, LIMIT, label="tool result") == exact

    bounded = truncate_text(HUGE, LIMIT, label="tool result")

    assert len(bounded) == LIMIT
    assert bounded.startswith("x" * 100)
    assert (
        "[tool result truncated: original 1000000 chars, "
        "limit 512 chars]"
    ) in bounded


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_oversized_tool_result_bounded_in_step_and_feedback(kind):
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "hi"},
                    )
                ]
            ),
            ModelResponse(content="done"),
        ]
    )
    runner = make_runner(kind, model, huge_registry())

    result = run(runner.run("echo huge"))

    assert result.stopped_reason == "completed"
    step = result.steps[0]
    assert step.status == "completed"
    assert step.result is not None
    assert len(step.result) == LIMIT
    assert "original 1000000 chars" in step.result
    # The copy fed back to the model is the identical bounded string.
    tool_messages = [
        message
        for message in model.requests[1]
        if message.role == "tool"
    ]
    assert len(tool_messages) == 1
    assert tool_messages[0].content == step.result


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_oversized_model_content_bounded_everywhere(orchestrator):
    service = AgentService(
        ScriptedModel([ModelResponse(content=HUGE)]),
        huge_registry(),
        max_tool_result_chars=LIMIT,
        orchestrator=orchestrator,
    )

    events = run(collect_stream(service.stream("say a lot")))

    done = events[-1]
    content = done.data["result"]["content"]
    assert len(content) == LIMIT
    assert (
        "[model content truncated: original 1000000 chars, "
        "limit 512 chars]"
    ) in content
    streamed = "".join(
        event.data["text"] for event in events if event.type == "token"
    )
    assert streamed == content


@pytest.mark.parametrize("kind", ["manual", "langgraph"])
def test_oversized_assistant_content_on_tool_turn_bounded(kind):
    model = ScriptedModel(
        [
            ModelResponse(
                content=HUGE,
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "hi"},
                    )
                ],
            ),
            ModelResponse(content="done"),
        ]
    )
    runner = make_runner(kind, model, huge_registry())

    result = run(runner.run("talk then echo"))

    assert result.stopped_reason == "completed"
    assistant = next(
        message
        for message in model.requests[1]
        if message.role == "assistant"
    )
    assert assistant.content is not None
    assert len(assistant.content) == LIMIT
    assert "model content truncated" in assistant.content


def test_under_limit_result_untouched():
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="echo",
            description="Echo text.",
            arguments_model=EchoArguments,
            handler=lambda text: text,
        )
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "hello"},
                    )
                ]
            ),
            ModelResponse(content="done"),
        ]
    )
    loop = AgentLoop(model, registry, max_tool_result_chars=LIMIT)

    result = run(loop.run("echo hello"))

    assert result.steps[0].result == "hello"
    assert result.content == "done"


def test_truncation_is_logged_with_counts_only(caplog):
    caplog.set_level(logging.INFO, logger="app.agent.loop")
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "hi"},
                    )
                ]
            ),
            ModelResponse(content=HUGE),
        ]
    )
    loop = AgentLoop(
        model, huge_registry(), max_tool_result_chars=LIMIT
    )

    run(loop.run("echo huge", request_id="size-request"))

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.agent.loop"
        and "truncated" in record.getMessage()
    ]
    by_event = {event["event"]: event for event in events}
    tool_event = by_event["agent.tool_result.truncated"]
    assert tool_event["request_id"] == "size-request"
    assert tool_event["tool"] == "echo"
    assert tool_event["original_chars"] == 1_000_000
    assert tool_event["limit"] == LIMIT
    content_event = by_event["agent.model_content.truncated"]
    assert content_event["original_chars"] == 1_000_000
    assert content_event["limit"] == LIMIT
    assert all("xxxx" not in record.getMessage() for record in caplog.records)


def test_approval_path_result_bounded_and_replayed_bounded(tmp_path):
    deleted: list[str] = []
    delete_call = ModelResponse(
        tool_calls=[
            ToolCall(
                id="delete-1",
                name="delete_record",
                arguments={"record_id": "record-1"},
            )
        ]
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            max_tool_result_chars=LIMIT,
        ),
        model_client=ScriptedModel([delete_call, delete_call]),
        tool_registry=huge_registry(deleted),
    )

    with TestClient(application) as client:
        first = client.post("/agent", json={"text": "delete record-1"})
        assert first.status_code == 200
        first_body = first.json()
        approved = client.post(
            f"/approvals/{first_body['approval_id']}/approve"
        )
        assert approved.status_code == 200
        approval = approved.json()["approval"]
        task = client.get(f"/tasks/{first_body['task_id']}").json()
        conversation = client.get(
            f"/conversations/{first_body['conversation_id']}"
        ).json()

        # Identical second approval replays the idempotency record;
        # the replayed result must be the same bounded string and
        # the handler must not run again.
        second = client.post("/agent", json={"text": "delete record-1"})
        second_body = second.json()
        replayed = client.post(
            f"/approvals/{second_body['approval_id']}/approve"
        )
        assert replayed.status_code == 200
        replayed_approval = replayed.json()["approval"]

    assert deleted == ["record-1"]
    assert len(approval["result"]) == LIMIT
    assert "original 1000000 chars" in approval["result"]
    assert task["status"] == "completed"
    assert task["output_text"] == approval["result"]
    completed_steps = [
        step for step in task["steps"] if step["status"] == "completed"
    ]
    assert completed_steps[0]["result"] == approval["result"]
    assistant_messages = [
        message["content"]
        for message in conversation["messages"]
        if message["role"] == "assistant"
    ]
    assert assistant_messages == [approval["result"]]
    assert replayed_approval["result"] == approval["result"]


def test_oversized_result_persisted_bounded_via_api(tmp_path):
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="echo-1",
                        name="echo",
                        arguments={"text": "hi"},
                    )
                ]
            ),
            ModelResponse(content=HUGE),
        ]
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            max_tool_result_chars=LIMIT,
        ),
        model_client=model,
        tool_registry=huge_registry(),
    )

    with TestClient(application) as client:
        response = client.post("/agent", json={"text": "echo huge"})
        assert response.status_code == 200
        body = response.json()
        task = client.get(f"/tasks/{body['task_id']}").json()
        conversation = client.get(
            f"/conversations/{body['conversation_id']}"
        ).json()

    assert len(body["steps"][0]["result"]) == LIMIT
    assert len(body["result"]) == LIMIT
    assert task["steps"][0]["result"] == body["steps"][0]["result"]
    assert task["output_text"] == body["result"]
    assistant_messages = [
        message["content"]
        for message in conversation["messages"]
        if message["role"] == "assistant"
    ]
    assert assistant_messages == [body["result"]]


@pytest.mark.parametrize("invalid", [511, 1_000_001, True, 2.5])
def test_invalid_limit_fails_fast(invalid, tmp_path):
    model = ScriptedModel([])
    registry = huge_registry()

    with pytest.raises(ValueError, match="max_tool_result_chars"):
        AgentLoop(model, registry, max_tool_result_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_result_chars"):
        LangGraphAgent(model, registry, max_tool_result_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_result_chars"):
        AgentService(model, registry, max_tool_result_chars=invalid)
    with pytest.raises(ValueError, match="max_tool_result_chars"):
        ApprovalService(
            SQLiteRepository(str(tmp_path / "agent.db")),
            registry,
            max_tool_result_chars=invalid,
        )
    with pytest.raises(ValueError, match="max_tool_result_chars"):
        Settings(max_tool_result_chars=invalid)


def test_settings_limit_default_and_environment_parsing():
    assert Settings.from_env({}).max_tool_result_chars == 20_000
    assert (
        Settings.from_env(
            {"AGENT_MAX_TOOL_RESULT_CHARS": "4096"}
        ).max_tool_result_chars
        == 4096
    )
    with pytest.raises(ValueError, match="AGENT_MAX_TOOL_RESULT_CHARS"):
        Settings.from_env({"AGENT_MAX_TOOL_RESULT_CHARS": "100"})
