from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.base import Message, ModelClient, ModelTimeoutError, ToolSchema
from app.models.mock import MockModelClient


class TimeoutModel(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ):
        raise ModelTimeoutError("timed out")


def make_app(tmp_path, model=None):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
        ),
        model_client=model or MockModelClient(),
    )


def test_agent_run_persists_completed_task_and_ordered_messages(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            "/agent",
            headers={"X-Request-ID": "persist-run-1"},
            json={"text": "calc 6*7"},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["result"] == "42"
        assert body["conversation_id"]
        assert body["task_id"]

        task = client.get(f"/tasks/{body['task_id']}")
        detail = client.get(f"/conversations/{body['conversation_id']}")

    assert task.status_code == 200
    task_body = task.json()
    assert task_body["status"] == "completed"
    assert task_body["request_id"] == "persist-run-1"
    assert task_body["output_text"] == "42"
    assert task_body["steps"][0]["tool"] == "calculator"
    assert task_body["model_calls"] == 2
    assert task_body["usage"]["total_tokens"] > 0
    assert task_body["started_at"] is not None
    assert task_body["finished_at"] is not None

    assert detail.status_code == 200
    assert [
        (message["role"], message["content"])
        for message in detail.json()["messages"]
    ] == [("user", "calc 6*7"), ("assistant", "42")]
    assert detail.json()["tasks"][0]["id"] == body["task_id"]


def test_agent_reuses_conversation_and_appends_history(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        first = client.post("/agent", json={"text": "calc 2+2"}).json()
        second = client.post(
            "/agent",
            json={
                "text": "todo follow up",
                "conversation_id": first["conversation_id"],
            },
        )
        detail = client.get(
            f"/conversations/{first['conversation_id']}"
        ).json()

    assert second.status_code == 200
    assert second.json()["conversation_id"] == first["conversation_id"]
    assert second.json()["task_id"] != first["task_id"]
    assert len(detail["messages"]) == 4
    assert len(detail["tasks"]) == 2
    assert [task["status"] for task in detail["tasks"]] == [
        "completed",
        "completed",
    ]


def test_missing_conversation_is_rejected_before_agent_execution(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            "/agent",
            json={"text": "calc 2+2", "conversation_id": "missing"},
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


def test_model_failure_marks_existing_conversation_task_failed(tmp_path):
    with TestClient(make_app(tmp_path, model=TimeoutModel())) as client:
        conversation = client.post(
            "/conversations",
            json={"title": "Timeout case"},
        ).json()
        response = client.post(
            "/agent",
            json={
                "text": "hello",
                "conversation_id": conversation["id"],
            },
        )
        detail = client.get(f"/conversations/{conversation['id']}").json()

    assert response.status_code == 504
    assert detail["tasks"][0]["status"] == "failed"
    assert detail["tasks"][0]["error_code"] == "MODEL_TIMEOUT"
    assert len(detail["messages"]) == 1
    assert detail["messages"][0]["role"] == "user"


def test_stream_completion_persists_task_and_assistant_message(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post(
            "/agent/stream",
            json={"text": "multi 5*5 -> persist stream"},
        )
        frames = response.text.strip().split("\n\n")
        done_data = frames[-1].split("data: ", 1)[1]
        import json

        done = json.loads(done_data)
        task = client.get(f"/tasks/{done['task_id']}").json()
        conversation = client.get(
            f"/conversations/{done['conversation_id']}"
        ).json()

    assert done["ok"] is True
    assert task["status"] == "completed"
    assert task["steps"][0]["tool"] == "calculator"
    assert task["steps"][1]["tool"] == "make_todo"
    assert [message["role"] for message in conversation["messages"]] == [
        "user",
        "assistant",
    ]
