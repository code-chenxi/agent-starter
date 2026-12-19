import asyncio
from dataclasses import dataclass

from fastapi.testclient import TestClient

from app.api.sse import parse_sse
from app.api.streaming import stream_with_disconnect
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


def run(coroutine):
    return asyncio.run(coroutine)


@dataclass
class SlowModel(ModelClient):
    mode: str = "mock"
    cancelled: bool = False
    calls: int = 0

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.calls += 1
        try:
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        return ModelResponse(content="late")


class DisconnectAfterFirstPoll:
    def __init__(self) -> None:
        self.checks = 0

    async def is_disconnected(self) -> bool:
        self.checks += 1
        return self.checks > 1


@dataclass
class TimeoutModel(ModelClient):
    mode: str = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        raise ModelTimeoutError("timed out")


def make_stream_client(model=None):
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=model or MockModelClient(),
    )
    return application


def test_sse_endpoint_emits_stable_frames_in_execution_order():
    client = TestClient(make_stream_client())

    response = client.post(
        "/agent/stream",
        headers={"X-Request-ID": "stream-http-123"},
        json={"text": "multi 23*4 -> stream plan"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-request-id"] == "stream-http-123"
    events = parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "status"
    assert names.count("tool_call") == 2
    assert names.count("tool_result") == 2
    assert "token" in names
    assert names[-1] == "done"
    assert events[-1][1]["ok"] is True
    assert events[-1][1]["result"]["request_id"] == "stream-http-123"
    assert events[-1][1]["result"]["steps"][0]["tool_call_id"] == "call_1"


def test_disconnect_cancels_the_model_producer():
    model = SlowModel()
    application = make_stream_client(model=model)
    service = application.state.model_client
    from app.agent.service import AgentService
    agent_service = AgentService(
        service,
        application.state.tool_registry,
    )

    async def consume():
        return [
            chunk
            async for chunk in stream_with_disconnect(
                agent_service.stream(
                    "wait for the model",
                    request_id="disconnect-123",
                ),
                DisconnectAfterFirstPoll(),
                request_id="disconnect-123",
                poll_interval=0.005,
            )
        ]

    chunks = run(consume())

    emitted = parse_sse("".join(chunks))
    assert [name for name, _ in emitted] == ["status"]
    assert model.calls == 1
    assert model.cancelled is True


def test_sse_model_failure_uses_the_uniform_error_envelope():
    client = TestClient(make_stream_client(model=TimeoutModel()))

    response = client.post(
        "/agent/stream",
        headers={"X-Request-ID": "stream-timeout-1"},
        json={"text": "hello"},
    )

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert [name for name, _ in events] == ["status", "error", "done"]
    error = events[1][1]["error"]
    assert error == {
        "code": "MODEL_TIMEOUT",
        "message": "模型请求超时，请稍后重试",
        "request_id": "stream-timeout-1",
    }
    assert events[2][1]["ok"] is False
