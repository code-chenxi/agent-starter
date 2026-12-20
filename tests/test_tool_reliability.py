import asyncio
import hashlib
import json
from typing import Any
import unicodedata

from fastapi.testclient import TestClient
from pydantic import BaseModel, field_validator

from app.agent.loop import AgentLoop
from app.approvals import ApprovalService
from app.approvals.service import _canonical_arguments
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


class ChargeOptions(BaseModel):
    retries: int = 2
    urgent: bool = False


class ChargeArguments(BaseModel):
    amount: float
    label: str
    mode: str = "fast"
    options: ChargeOptions = ChargeOptions()
    tags: set[str] = set()

    @field_validator("label")
    @classmethod
    def strip_label(cls, value: str) -> str:
        return value.strip()


class PayloadArguments(BaseModel):
    payload: Any


def approval_service(tmp_path, calls, arguments_model=ChargeArguments):
    def handler(**values):
        calls.append(values)
        return json.dumps({"charged": True}, separators=(",", ":"))

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="charge",
            description="Charge after approval.",
            arguments_model=arguments_model,
            handler=handler,
            requires_approval=True,
            side_effect=True,
        )
    )
    repository = SQLiteRepository(tmp_path / "idempotency-normalization.db")
    return ApprovalService(repository, registry), repository


def approve_arguments(service, repository, arguments, request_id):
    conversation = repository.create_conversation("Idempotency")
    task = repository.create_task(conversation.id, "charge", request_id)
    repository.mark_task_running(task.id)
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id=f"call-{request_id}",
        tool_name="charge",
        arguments=arguments,
        steps=[],
        usage={},
        model_calls=1,
    )
    return asyncio.run(service.approve(approval.id))[0]


def test_equivalent_side_effect_arguments_execute_once(tmp_path):
    calls: list[dict] = []
    service, repository = approval_service(tmp_path, calls)
    composed = unicodedata.normalize("NFC", "café")
    decomposed = unicodedata.normalize("NFD", "café")

    first = approve_arguments(
        service,
        repository,
        {"amount": 1, "label": f" {composed} ", "tags": ["b", "a"]},
        "request-equivalent-1",
    )
    second = approve_arguments(
        service,
        repository,
        {
            "tags": ["a", "b"],
            "options": {"urgent": False, "retries": 2},
            "mode": "fast",
            "label": decomposed,
            "amount": 1.0,
        },
        "request-equivalent-2",
    )

    assert len(calls) == 1
    assert first.status == second.status == "approved"
    assert second.result == first.result
    repository.close()


def test_nested_numeric_spellings_share_idempotency_key(tmp_path):
    calls: list[dict] = []
    service, repository = approval_service(tmp_path, calls, PayloadArguments)

    approve_arguments(
        service,
        repository,
        {"payload": {"b": 1, "a": [1.0, -0.0, {"x": 100}]}},
        "request-nested-1",
    )
    approve_arguments(
        service,
        repository,
        {"payload": {"a": [1, 0, {"x": 1e2}], "b": 1.0}},
        "request-nested-2",
    )

    assert len(calls) == 1
    repository.close()


def test_semantically_distinct_arguments_execute_separately(tmp_path):
    calls: list[dict] = []
    service, repository = approval_service(tmp_path, calls, PayloadArguments)

    for index, payload in enumerate(["1", 1, True, 1.5]):
        approve_arguments(
            service,
            repository,
            {"payload": payload},
            f"request-distinct-{index}",
        )

    assert [call["payload"] for call in calls] == ["1", 1, True, 1.5]
    repository.close()


def test_canonical_arguments_normalize_unicode_keys_and_keep_legacy_form():
    composed = unicodedata.normalize("NFC", "café")
    decomposed = unicodedata.normalize("NFD", "café")

    assert _canonical_arguments({composed: 1}) == _canonical_arguments(
        {decomposed: 1.0}
    )
    # Plain arguments must hash exactly as before normalization was
    # added, so previously recorded operations stay reachable.
    canonical = _canonical_arguments({"record_id": "cancel-once"})
    assert canonical == '{"record_id":"cancel-once"}'
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == (
        hashlib.sha256(b'{"record_id":"cancel-once"}').hexdigest()
    )


def test_invalid_side_effect_arguments_still_record_failure(tmp_path):
    calls: list[dict] = []
    service, repository = approval_service(tmp_path, calls)
    arguments = {"amount": "not-a-number", "label": "café"}

    first = approve_arguments(
        service, repository, arguments, "request-invalid-1"
    )
    second = approve_arguments(
        service, repository, arguments, "request-invalid-2"
    )

    assert calls == []
    assert first.status == second.status == "failed"
    assert first.error_code == second.error_code == "TOOL_ARGUMENTS_INVALID"
    repository.close()
