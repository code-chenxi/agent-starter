import asyncio
import json

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.base import ModelClient, ModelResponse
from app.observability.middleware import (
    MAX_REQUEST_BODY_BYTES,
    RequestContextMiddleware,
)


class CountingModel(ModelClient):
    mode = "mock"

    def __init__(self):
        self.calls = 0

    async def generate(self, messages, tools=None):
        self.calls += 1
        return ModelResponse(content="ok")


def make_client(model):
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=model,
    )
    return TestClient(application)


def padded_body(total_bytes):
    skeleton = json.dumps({"text": "hello", "padding": ""}).encode()
    padding = total_bytes - len(skeleton)
    assert padding >= 0
    return json.dumps({"text": "hello", "padding": "x" * padding}).encode()


def test_oversized_declared_body_is_413_and_handler_never_runs():
    model = CountingModel()
    client = make_client(model)

    response = client.post(
        "/agent",
        content=padded_body(MAX_REQUEST_BODY_BYTES + 1),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 413
    error = response.json()["error"]
    assert error["code"] == "REQUEST_BODY_TOO_LARGE"
    assert error["request_id"] == response.headers["X-Request-ID"]
    assert model.calls == 0


def test_body_exactly_at_limit_is_accepted():
    model = CountingModel()
    client = make_client(model)
    body = padded_body(MAX_REQUEST_BODY_BYTES)
    assert len(body) == MAX_REQUEST_BODY_BYTES

    response = client.post(
        "/agent",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json()["result"] == "ok"
    assert model.calls == 1


def test_normal_and_streaming_requests_are_unaffected():
    model = CountingModel()
    client = make_client(model)

    assert client.get("/health").status_code == 200
    created = client.post("/conversations", json={"title": "t"})
    assert created.status_code == 201
    streamed = client.post("/agent/stream", json={"text": "hello"})
    assert streamed.status_code == 200
    assert streamed.headers["content-type"].startswith("text/event-stream")
    assert '"ok"' in streamed.text or "done" in streamed.text


def _run_middleware(chunks, *, declared_length=None):
    received_by_app = []
    sent = []
    messages = [
        {
            "type": "http.request",
            "body": chunk,
            "more_body": index < len(chunks) - 1,
        }
        for index, chunk in enumerate(chunks)
    ]

    async def app(scope, receive, send):
        message = await receive()
        received_by_app.append(message["body"])
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-length", b"2")],
            }
        )
        await send({"type": "http.response.body", "body": b"ok"})

    async def receive():
        if messages:
            return messages.pop(0)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    headers = [(b"content-type", b"application/json")]
    if declared_length is not None:
        headers.append(
            (b"content-length", str(declared_length).encode("ascii"))
        )
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/agent",
        "headers": headers,
    }
    middleware = RequestContextMiddleware(app, max_body_bytes=16)
    asyncio.run(middleware(scope, receive, send))
    return received_by_app, sent


def test_chunked_body_without_declared_length_is_counted():
    received_by_app, sent = _run_middleware([b"x" * 10, b"y" * 10])

    assert received_by_app == []
    assert sent[0]["status"] == 413
    payload = json.loads(sent[1]["body"])
    assert payload["error"]["code"] == "REQUEST_BODY_TOO_LARGE"
    assert payload["error"]["request_id"]
    assert (b"x-request-id", payload["error"]["request_id"].encode()) in sent[
        0
    ]["headers"]


def test_chunked_body_at_limit_is_replayed_to_app():
    received_by_app, sent = _run_middleware([b"x" * 8, b"y" * 8])

    assert received_by_app == [b"x" * 8 + b"y" * 8]
    assert sent[0]["status"] == 200
