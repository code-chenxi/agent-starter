import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.config import Settings
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelProviderError,
    ModelResponse,
    ModelResponseError,
    ModelTimeoutError,
    ModelTransientError,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.tools.registry import ToolSpec, build_default_registry

TOOL_EXECUTION_ERROR = {
    "code": "TOOL_EXECUTION_FAILED",
    "message": "工具执行失败，请检查输入后重试",
}


class StubModel(ModelClient):
    mode = "mock"

    def __init__(self, outcome):
        self.outcome = outcome
        self.calls = []

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.calls.append((messages, tools))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class EmptyArguments(BaseModel):
    pass


def make_client(model=None, registry=None):
    application = create_app(
        Settings(model_mode="mock"),
        model_client=model or MockModelClient(),
        tool_registry=registry or build_default_registry(),
    )
    return TestClient(application), application


def test_health_reports_active_mode_and_registered_tools():
    client, _ = make_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "mode": "mock",
        "tools": ["calculator", "make_todo"],
    }


def test_real_mode_without_credentials_falls_back_to_working_mock_api():
    application = create_app(Settings(model_mode="real"))
    client = TestClient(application)

    health = client.get("/health")
    response = client.post("/agent", json={"text": "calc 6*7"})

    assert health.json()["mode"] == "mock"
    assert response.status_code == 200
    assert response.json()["result"] == "42"


def test_calculator_uses_injected_model_and_registry():
    model = MockModelClient()
    client, application = make_client(model=model)

    response = client.post("/agent", json={"text": "calc 12*8+5"})

    assert response.status_code == 200
    assert response.json() == {
        "tool": "calculator",
        "args": {"expr": "12*8+5"},
        "result": "101",
    }
    assert application.state.model_client is model


def test_make_todo_keeps_existing_response_shape():
    client, _ = make_client()

    response = client.post("/agent", json={"text": "todo 明天下午3点开会"})

    assert response.status_code == 200
    assert response.json()["tool"] == "make_todo"
    assert "明天下午3点开会" in response.json()["result"]


def test_plain_text_returns_model_content():
    model = StubModel(ModelResponse(content="hello"))
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "hello"})

    assert response.status_code == 200
    assert response.json() == {"tool": None, "args": {}, "result": "hello"}
    schemas = model.calls[0][1]
    assert [schema.name for schema in schemas] == ["calculator", "make_todo"]


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_or_whitespace_text_is_rejected(text):
    client, _ = make_client()

    response = client.post("/agent", json={"text": text})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "text",
    ["calc 1/0", "calc True+1", "calc 1e999", "calc 1e308*10"],
)
def test_calculator_rejects_invalid_or_non_finite_expressions(text):
    client, _ = make_client()

    response = client.post("/agent", json={"text": text})

    assert response.status_code == 422
    assert response.json() == {"detail": TOOL_EXECUTION_ERROR}


def test_unknown_tool_is_rejected_by_registry():
    model = StubModel(
        ModelResponse(
            tool_calls=[
                ToolCall(id="call_1", name="nope", arguments={}),
            ]
        )
    )
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "run unknown tool"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "TOOL_NOT_FOUND"


@pytest.mark.parametrize(
    "arguments",
    [{}, {"expr": 123}, {"expr": "1+1", "extra": True}],
)
def test_invalid_tool_arguments_are_rejected(arguments):
    model = StubModel(
        ModelResponse(
            tool_calls=[
                ToolCall(id="call_1", name="calculator", arguments=arguments),
            ]
        )
    )
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "calc 1+1"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "TOOL_ARGUMENTS_INVALID"


def test_tool_exception_is_hidden_and_logged(caplog):
    internal_error = "internal-secret-detail"

    def broken_tool() -> str:
        raise RuntimeError(internal_error)

    registry = build_default_registry()
    registry.register(
        ToolSpec(
            name="broken",
            description="Always fails.",
            arguments_model=EmptyArguments,
            handler=broken_tool,
        )
    )
    model = StubModel(
        ModelResponse(
            tool_calls=[
                ToolCall(id="call_1", name="broken", arguments={}),
            ]
        )
    )
    client, _ = make_client(model=model, registry=registry)
    caplog.set_level(logging.ERROR, logger="app.main")

    response = client.post("/agent", json={"text": "trigger failure"})

    assert response.status_code == 422
    assert response.json() == {"detail": TOOL_EXECUTION_ERROR}
    assert internal_error not in response.text
    assert any(record.name == "app.main" for record in caplog.records)
    assert isinstance(caplog.records[-1].exc_info[1], RuntimeError)


@pytest.mark.parametrize(
    ("error", "status_code", "code"),
    [
        (ModelTimeoutError("timed out"), 504, "MODEL_TIMEOUT"),
        (ModelTransientError("unavailable"), 503, "MODEL_PROVIDER_UNAVAILABLE"),
        (ModelProviderError("bad upstream"), 502, "MODEL_PROVIDER_ERROR"),
        (ModelResponseError("bad payload"), 502, "MODEL_OUTPUT_INVALID"),
    ],
)
def test_model_failures_return_stable_errors(error, status_code, code):
    client, _ = make_client(model=StubModel(error))

    response = client.post("/agent", json={"text": "hello"})

    assert response.status_code == status_code
    assert response.json()["detail"]["code"] == code
    assert str(error) not in response.text
