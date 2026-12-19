import asyncio
import json

from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.loop import AgentLoop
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
from app.models.mock import MockModelClient
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class EchoArguments(BaseModel):
    text: str


class SequenceModel(ModelClient):
    mode = "mock"

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = list(responses)

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        del messages, tools
        return self._responses.pop(0)


def slow_registry(calls: list[str], timeout: float = 0.01) -> ToolRegistry:
    async def slow_tool(text: str) -> str:
        calls.append(text)
        await asyncio.sleep(0.05)
        return text

    registry = ToolRegistry(default_timeout_seconds=timeout)
    registry.register(
        ToolSpec(
            name="slow_tool",
            description="Wait longer than the configured timeout.",
            arguments_model=EchoArguments,
            handler=slow_tool,
        )
    )
    return registry


def timeout_model() -> SequenceModel:
    return SequenceModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="slow-1",
                        name="slow_tool",
                        arguments={"text": "wait"},
                    )
                ]
            ),
            ModelResponse(content="recovered"),
        ]
    )


def test_tool_timeout_setting_is_validated_and_forwarded():
    settings = Settings.from_env({"AGENT_TOOL_TIMEOUT_SECONDS": "2.5"})

    assert settings.tool_timeout_seconds == 2.5
    assert Settings(tool_timeout_seconds=0.01).tool_timeout_seconds == 0.01


def test_tool_timeout_is_enforced_by_manual_and_langgraph_runners():
    for runner_type in (AgentLoop, LangGraphAgent):
        calls: list[str] = []
        runner = runner_type(
            timeout_model(),
            slow_registry(calls),
            max_steps=3,
        )

        result = asyncio.run(runner.run("try slow tool", request_id=runner_type.__name__))

        assert result.content == "recovered"
        assert calls == ["wait"]
        assert result.steps[0].error_code == "TOOL_TIMEOUT"
        assert result.steps[0].status == "failed"


def test_tool_timeout_maps_to_stable_public_error(tmp_path):
    calls: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "timeout.db"),
            tool_timeout_seconds=0.01,
        ),
        model_client=timeout_model(),
        tool_registry=slow_registry(calls),
    )

    with TestClient(application) as client:
        response = client.post(
            "/agent",
            headers={"X-Request-ID": "tool-timeout-request"},
            json={"text": "try slow tool"},
        )
        conversation = application.state.repository.list_conversations()[0]
        task = application.state.repository.list_tasks(conversation.id)[0]

    assert calls == ["wait"]
    assert response.status_code == 504
    assert response.json()["error"] == {
        "code": "TOOL_TIMEOUT",
        "message": "工具执行超时，请稍后重试",
        "request_id": "tool-timeout-request",
    }
    assert task.error_code == "TOOL_TIMEOUT"


def test_idempotency_claim_is_atomic_and_reused_after_restart(tmp_path):
    database = tmp_path / "idempotency.db"
    repository = SQLiteRepository(database)
    arguments_json = '{"record_id":"record-1"}'

    first, claimed = repository.claim_tool_operation(
        "delete_record:test",
        "delete_record",
        arguments_json,
    )
    second, claimed_again = repository.claim_tool_operation(
        "delete_record:test",
        "delete_record",
        arguments_json,
    )
    repository.finish_tool_operation(
        "delete_record:test",
        status="completed",
        result='{"deleted":true}',
    )
    repository.close()

    reopened = SQLiteRepository(database)
    reused, claimed_after_restart = reopened.claim_tool_operation(
        "delete_record:test",
        "delete_record",
        arguments_json,
    )

    assert claimed is True
    assert second.status == "in_progress"
    assert claimed_again is False
    assert claimed_after_restart is False
    assert reused.status == "completed"
    assert reused.result == '{"deleted":true}'
    assert first.operation_key == reused.operation_key
    reopened.close()


def side_effect_registry(calls: list[str]) -> ToolRegistry:
    class DeleteArguments(BaseModel):
        record_id: str

    def delete(record_id: str) -> str:
        calls.append(record_id)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete after approval.",
            arguments_model=DeleteArguments,
            handler=delete,
            requires_approval=True,
            side_effect=True,
        )
    )
    return registry


def test_duplicate_requests_execute_an_approved_side_effect_once(tmp_path):
    calls: list[str] = []
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "duplicate.db"),
        ),
        model_client=MockModelClient(),
        tool_registry=side_effect_registry(calls),
    )

    with TestClient(application) as client:
        first = client.post(
            "/agent",
            json={"text": "delete record-duplicate"},
        ).json()
        second = client.post(
            "/agent",
            json={"text": "delete record-duplicate"},
        ).json()

        first_result = client.post(
            f"/approvals/{first['approval_id']}/approve"
        )
        second_result = client.post(
            f"/approvals/{second['approval_id']}/approve"
        )
        repeated = client.post(
            f"/approvals/{second['approval_id']}/approve"
        )
        first_task = client.get(f"/tasks/{first['task_id']}").json()
        second_task = client.get(f"/tasks/{second['task_id']}").json()

    assert calls == ["record-duplicate"]
    assert first_result.json()["approval"]["status"] == "approved"
    assert second_result.json()["approval"]["status"] == "approved"
    assert repeated.json()["approval"]["status"] == "approved"
    assert first_task["status"] == "completed"
    assert second_task["status"] == "completed"
    assert (
        second_result.json()["approval"]["result"]
        == first_result.json()["approval"]["result"]
    )
