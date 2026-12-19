import asyncio
import logging

import pytest
from fastapi.testclient import TestClient

from app.agent.execution import AgentExecutionStore
from app.agent.service import AgentService
from app.api.sse import parse_sse
from app.core.config import Settings
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ModelUsage,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient


class TimeoutModel(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ):
        raise ModelTimeoutError("timed out")


class SlowModel(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        await asyncio.sleep(5)
        return ModelResponse(content="late")


class FailsSecondModel(ModelClient):
    mode = "mock"

    def __init__(self) -> None:
        self.calls = 0

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        del messages, tools
        self.calls += 1
        if self.calls == 1:
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="calc-before-model-failure",
                        name="calculator",
                        arguments={"expr": "6*7"},
                    )
                ],
                usage=ModelUsage(
                    prompt_tokens=13,
                    completion_tokens=7,
                ),
            )
        raise ModelTimeoutError("second model call timed out")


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


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
@pytest.mark.parametrize(
    (
        "text",
        "max_steps",
        "expected_code",
        "expected_failure_class",
        "expected_step_status",
        "expected_model_calls",
    ),
    [
        (
            "calc 1/0",
            6,
            "TOOL_EXECUTION_FAILED",
            "tool_failure",
            "failed",
            2,
        ),
        (
            "calc 2+2",
            1,
            "AGENT_MAX_STEPS_EXCEEDED",
            "step_limit",
            "completed",
            1,
        ),
    ],
)
def test_stream_domain_failure_preserves_model_usage_and_trace(
    tmp_path,
    orchestrator,
    text,
    max_steps,
    expected_code,
    expected_failure_class,
    expected_step_status,
    expected_model_calls,
):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "stream-failure.db"),
            orchestrator=orchestrator,
            max_agent_steps=max_steps,
        )
    )

    with TestClient(application) as client:
        response = client.post(
            "/agent/stream",
            headers={"X-Request-ID": "stream-domain-failure"},
            json={"text": text},
        )
        events = parse_sse(response.text)
        task_id = events[-1][1]["task_id"]
        task = client.get(f"/tasks/{task_id}").json()
        trace = client.get(f"/tasks/{task_id}/trace").json()

    assert response.status_code == 200
    assert [name for name, _ in events][-2:] == ["error", "done"]
    error = next(data for name, data in events if name == "error")
    done = events[-1][1]
    assert error["error"]["code"] == expected_code
    assert done["ok"] is False
    assert done["result"]["model_calls"] == expected_model_calls
    assert done["result"]["usage"]["total_tokens"] > 0
    assert done["result"]["steps"][0]["status"] == expected_step_status

    assert task["status"] == "failed"
    assert task["error_code"] == expected_code
    assert task["model_calls"] == expected_model_calls
    assert task["usage"]["total_tokens"] > 0
    assert task["steps"] == done["result"]["steps"]

    assert trace["status"] == "failed"
    assert trace["failure_code"] == expected_code
    assert trace["failure_class"] == expected_failure_class
    assert trace["model_calls"] == expected_model_calls
    assert trace["usage"] == task["usage"]
    assert trace["events"][-1]["name"] == "task.failed"
    assert (
        len(
            [
                event
                for event in trace["events"]
                if event["name"] == "model.call"
            ]
        )
        == expected_model_calls
    )


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_stream_model_failure_preserves_partial_usage_and_trace(
    tmp_path,
    orchestrator,
):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "stream-model-failure.db"),
            orchestrator=orchestrator,
        ),
        model_client=FailsSecondModel(),
    )

    with TestClient(application) as client:
        response = client.post(
            "/agent/stream",
            headers={"X-Request-ID": "stream-model-failure"},
            json={"text": "calculate before failing"},
        )
        events = parse_sse(response.text)
        done = events[-1][1]
        task = client.get(f"/tasks/{done['task_id']}").json()
        trace = client.get(f"/tasks/{done['task_id']}/trace").json()

    assert response.status_code == 200
    assert [name for name, _ in events] == [
        "status",
        "tool_call",
        "tool_result",
        "error",
        "done",
    ]
    error = next(data for name, data in events if name == "error")
    assert error["error"] == {
        "code": "MODEL_TIMEOUT",
        "message": "模型请求超时，请稍后重试",
        "request_id": "stream-model-failure",
    }
    assert done["ok"] is False
    assert done["request_id"] == "stream-model-failure"
    assert done["reason"] == "model_error"
    partial = done["result"]
    assert partial["stopped_reason"] == "model_error"
    assert partial["model_calls"] == 1
    assert partial["usage"] == {
        "prompt_tokens": 13,
        "completion_tokens": 7,
        "total_tokens": 20,
    }
    assert partial["steps"][0]["tool"] == "calculator"
    assert partial["steps"][0]["status"] == "completed"

    assert task["status"] == "failed"
    assert task["error_code"] == "MODEL_TIMEOUT"
    assert task["steps"] == partial["steps"]
    assert task["model_calls"] == 1
    assert task["usage"] == partial["usage"]

    assert trace["failure_code"] == "MODEL_TIMEOUT"
    assert trace["failure_class"] == "model_timeout"
    assert trace["model_calls"] == 1
    assert trace["usage"] == partial["usage"]
    assert (
        len(
            [
                event
                for event in trace["events"]
                if event["name"] == "model.call"
            ]
        )
        == 1
    )


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_agent_model_failure_preserves_partial_usage_and_trace(
    tmp_path,
    orchestrator,
):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "model-failure.db"),
            orchestrator=orchestrator,
        ),
        model_client=FailsSecondModel(),
    )

    with TestClient(application) as client:
        response = client.post(
            "/agent",
            headers={"X-Request-ID": "model-failure"},
            json={"text": "calculate before failing"},
        )
        conversations = client.get("/conversations").json()
        task_id = client.get(
            f"/conversations/{conversations[0]['id']}"
        ).json()["tasks"][0]["id"]
        task = client.get(f"/tasks/{task_id}").json()
        trace = client.get(f"/tasks/{task_id}/trace").json()

    assert response.status_code == 504
    assert response.json() == {
        "error": {
            "code": "MODEL_TIMEOUT",
            "message": "模型请求超时，请稍后重试",
            "request_id": "model-failure",
        }
    }
    assert task["status"] == "failed"
    assert task["error_code"] == "MODEL_TIMEOUT"
    assert task["steps"][0]["tool"] == "calculator"
    assert task["steps"][0]["status"] == "completed"
    assert task["model_calls"] == 1
    assert task["usage"] == {
        "prompt_tokens": 13,
        "completion_tokens": 7,
        "total_tokens": 20,
    }

    assert trace["failure_code"] == "MODEL_TIMEOUT"
    assert trace["failure_class"] == "model_timeout"
    assert trace["model_calls"] == 1
    assert trace["usage"] == task["usage"]
    assert (
        len(
            [
                event
                for event in trace["events"]
                if event["name"] == "model.call"
            ]
        )
        == 1
    )


def test_missing_task_returns_uniform_404(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get(
            "/tasks/missing",
            headers={"X-Request-ID": "missing-task-1"},
        )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "TASK_NOT_FOUND",
            "message": "任务不存在",
            "request_id": "missing-task-1",
        }
    }


def test_conversation_and_task_survive_application_restart(tmp_path):
    database = str(tmp_path / "restart.db")
    settings = Settings(model_mode="mock", database_path=database)

    with TestClient(create_app(settings)) as first:
        created = first.post(
            "/agent",
            headers={"X-Request-ID": "before-restart"},
            json={"text": "todo survive restart"},
        ).json()

    with TestClient(create_app(settings)) as restarted:
        task = restarted.get(f"/tasks/{created['task_id']}")
        conversation = restarted.get(
            f"/conversations/{created['conversation_id']}"
        )

    assert task.status_code == 200
    assert task.json()["status"] == "completed"
    assert task.json()["request_id"] == "before-restart"
    assert conversation.status_code == 200
    assert len(conversation.json()["messages"]) == 2
    assert conversation.json()["tasks"][0]["id"] == created["task_id"]


def test_database_failure_returns_503_with_request_id(tmp_path, caplog):
    invalid_database = tmp_path / "directory-not-a-database"
    invalid_database.mkdir()
    application = create_app(
        Settings(model_mode="mock", database_path=str(invalid_database))
    )
    caplog.set_level(logging.ERROR)

    with TestClient(application) as client:
        health = client.get("/health")
        response = client.get(
            "/conversations",
            headers={"X-Request-ID": "database-down-1"},
        )

    assert health.status_code == 200
    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "PERSISTENCE_ERROR",
            "message": "数据存储暂时不可用",
            "request_id": "database-down-1",
        }
    }
    assert any(
        "persistence.failed" in record.getMessage()
        and "database-down-1" in record.getMessage()
        for record in caplog.records
    )


def test_cancelled_stream_marks_persisted_task_failed():
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=SlowModel(),
    )
    repository = application.state.repository
    service = AgentService(SlowModel(), application.state.tool_registry)
    store = AgentExecutionStore(service, repository)

    async def exercise():
        context = store.prepare("slow request", "cancel-request")
        events = store.stream(context, "slow request", "cancel-request")
        status = await events.__anext__()
        assert status.type == "status"
        pending = asyncio.create_task(events.__anext__())
        await asyncio.sleep(0.02)
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        await events.aclose()
        return context

    context = asyncio.run(exercise())
    task = repository.get_task(context.task_id)

    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "CLIENT_DISCONNECTED"
