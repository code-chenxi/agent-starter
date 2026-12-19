from fastapi.testclient import TestClient

from app.api.sse import parse_sse
from app.core.config import Settings
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ToolSchema,
)
from app.models.mock import MockModelClient


class TimeoutModel(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        raise ModelTimeoutError("timed out")


def make_client(model=None):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            orchestrator="langgraph",
        ),
        model_client=model or MockModelClient(),
    )
    return TestClient(application)


def test_langgraph_regular_api_preserves_contract_and_persistence():
    with make_client() as client:
        response = client.post(
            "/agent",
            json={"text": "multi 23*4 -> graph review"},
        )
        body = response.json()
        conversation = client.get(
            f"/conversations/{body['conversation_id']}"
        ).json()
        task = client.get(f"/tasks/{body['task_id']}").json()

    assert response.status_code == 200
    assert body["status"] == "completed"
    assert [step["tool"] for step in body["steps"]] == [
        "calculator",
        "make_todo",
    ]
    assert "92" in body["result"]
    assert task["status"] == "completed"
    assert [message["role"] for message in conversation["messages"]] == [
        "user",
        "assistant",
    ]


def test_langgraph_stream_api_preserves_sse_and_task_lifecycle():
    with make_client() as client:
        response = client.post(
            "/agent/stream",
            headers={"X-Request-ID": "langgraph-stream-1"},
            json={"text": "multi 6*7 -> stream graph"},
        )
        events = parse_sse(response.text)
        done = events[-1][1]
        task = client.get(f"/tasks/{done['task_id']}").json()

    assert response.status_code == 200
    assert [name for name, _ in events if name == "tool_call"] == [
        "tool_call",
        "tool_call",
    ]
    assert [name for name, _ in events if name == "tool_result"] == [
        "tool_result",
        "tool_result",
    ]
    assert done["ok"] is True
    assert done["result"]["request_id"] == "langgraph-stream-1"
    assert task["status"] == "completed"


def test_langgraph_api_preserves_persisted_approval_pause():
    with make_client() as client:
        response = client.post(
            "/agent",
            json={"text": "delete record-graph"},
        )
        body = response.json()
        approval = client.get(
            f"/approvals/{body['approval_id']}"
        ).json()

    assert response.status_code == 200
    assert body["status"] == "approval_required"
    assert body["pending_action"] == {
        "tool": "delete_record",
        "arguments": {"record_id": "record-graph"},
    }
    assert approval["status"] == "pending"


def test_langgraph_api_uses_the_standard_model_error_envelope():
    with make_client(TimeoutModel()) as client:
        response = client.post(
            "/agent",
            headers={"X-Request-ID": "langgraph-timeout-1"},
            json={"text": "hello"},
        )

    assert response.status_code == 504
    assert response.json()["error"] == {
        "code": "MODEL_TIMEOUT",
        "message": "模型请求超时，请稍后重试",
        "request_id": "langgraph-timeout-1",
    }
