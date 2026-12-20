import logging
import json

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


def error_payload(response):
    payload = response.json()["error"]
    assert payload["request_id"] == response.headers["X-Request-ID"]
    return payload


class StubModel(ModelClient):
    mode = "mock"

    def __init__(self, outcome):
        self.outcome = outcome
        self.sequence = list(outcome) if isinstance(outcome, list) else None
        self.calls = []

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.calls.append((messages, tools))
        outcome = self.sequence.pop(0) if self.sequence else self.outcome
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class EmptyArguments(BaseModel):
    pass


def make_client(model=None, registry=None):
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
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
        "orchestrator": "manual",
        "tools": [
            "calculator",
            "convert_units",
            "delete_record",
            "make_todo",
            "word_count",
        ],
    }


def test_real_mode_without_credentials_falls_back_to_working_mock_api():
    application = create_app(
        Settings(model_mode="real", database_path=":memory:")
    )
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
    body = response.json()
    assert body["tool"] == "calculator"
    assert body["args"] == {"expr": "12*8+5"}
    assert body["result"] == "101"
    assert body["steps"][0]["tool_call_id"] == "call_1"
    assert body["model_calls"] == 2
    assert len(body["request_id"]) == 32
    assert application.state.model_client is model


def test_make_todo_keeps_existing_response_shape():
    client, _ = make_client()

    response = client.post("/agent", json={"text": "todo 明天下午3点开会"})

    assert response.status_code == 200
    assert response.json()["tool"] == "make_todo"
    assert "明天下午3点开会" in response.json()["result"]


def test_multi_step_request_runs_calculator_then_todo():
    client, _ = make_client()

    response = client.post(
        "/agent",
        json={"text": "multi 23*4 -> plan review"},
    )

    assert response.status_code == 200
    body = response.json()
    assert [step["tool"] for step in body["steps"]] == ["calculator", "make_todo"]
    assert [step["tool_call_id"] for step in body["steps"]] == ["call_1", "call_2"]
    assert "92" in body["result"]
    assert body["model_calls"] == 3


def test_plain_text_returns_model_content():
    model = StubModel(ModelResponse(content="hello"))
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "hello"})

    assert response.status_code == 200
    assert response.json()["tool"] is None
    assert response.json()["args"] == {}
    assert response.json()["result"] == "hello"
    assert response.json()["steps"] == []
    schemas = model.calls[0][1]
    assert [schema.name for schema in schemas] == [
        "calculator",
        "convert_units",
        "delete_record",
        "make_todo",
        "word_count",
    ]


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_or_whitespace_text_is_rejected(text):
    client, _ = make_client()

    response = client.post("/agent", json={"text": text})

    assert response.status_code == 422
    payload = error_payload(response)
    assert payload["code"] == "VALIDATION_ERROR"
    assert payload["details"][0]["location"] == "body.text"


@pytest.mark.parametrize(
    "text",
    ["calc 1/0", "calc True+1", "calc 1e999", "calc 1e308*10"],
)
def test_calculator_rejects_invalid_or_non_finite_expressions(text):
    client, _ = make_client()

    response = client.post("/agent", json={"text": text})

    assert response.status_code == 422
    assert error_payload(response)["code"] == TOOL_EXECUTION_ERROR["code"]
    assert error_payload(response)["message"] == TOOL_EXECUTION_ERROR["message"]


def test_unknown_tool_is_rejected_by_registry():
    model = StubModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call_1", name="nope", arguments={}),
                ]
            ),
            ModelResponse(content="Cannot use that tool."),
        ]
    )
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "run unknown tool"})

    assert response.status_code == 422
    assert error_payload(response)["code"] == "TOOL_NOT_FOUND"


@pytest.mark.parametrize(
    "arguments",
    [{}, {"expr": 123}, {"expr": "1+1", "extra": True}],
)
def test_invalid_tool_arguments_are_rejected(arguments):
    model = StubModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call_1", name="calculator", arguments=arguments),
                ]
            ),
            ModelResponse(content="The arguments were invalid."),
        ]
    )
    client, _ = make_client(model=model)

    response = client.post("/agent", json={"text": "calc 1+1"})

    assert response.status_code == 422
    assert error_payload(response)["code"] == "TOOL_ARGUMENTS_INVALID"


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
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id="call_1", name="broken", arguments={}),
                ]
            ),
            ModelResponse(content="The tool failed."),
        ]
    )
    client, _ = make_client(model=model, registry=registry)
    caplog.set_level(logging.ERROR, logger="app.agent.loop")

    response = client.post(
        "/agent",
        headers={"X-Request-ID": "tool-failure-1"},
        json={"text": "trigger failure"},
    )

    assert response.status_code == 422
    assert error_payload(response)["code"] == TOOL_EXECUTION_ERROR["code"]
    assert internal_error not in response.text
    # The failure is logged structured and correlated, with
    # only the exception type: a handler message may embed
    # argument values, so neither it nor a traceback is logged.
    assert internal_error not in caplog.text
    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.agent.loop"
    ]
    failed = next(
        event for event in events if event["event"] == "agent.tool.failed"
    )
    assert failed["request_id"] == "tool-failure-1"
    assert failed["task_id"]
    assert failed["tool"] == "broken"
    assert failed["exception_type"] == "RuntimeError"
    assert not any(record.exc_info for record in caplog.records)


def test_agent_step_limit_returns_stable_error():
    registry = build_default_registry()
    model = StubModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(id=f"call_{index}", name="calculator", arguments={"expr": "1+1"})
                ]
            )
            for index in range(2)
        ]
    )
    application = create_app(
        Settings(
            model_mode="mock",
            max_agent_steps=2,
            database_path=":memory:",
        ),
        model_client=model,
        tool_registry=registry,
    )

    response = TestClient(application).post("/agent", json={"text": "loop"})

    assert response.status_code == 422
    assert error_payload(response)["code"] == "AGENT_MAX_STEPS_EXCEEDED"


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
    assert error_payload(response)["code"] == code
    assert str(error) not in response.text


def test_request_id_header_and_logs_share_the_same_identifier(caplog):
    caplog.set_level(logging.INFO)
    client, _ = make_client(model=MockModelClient())

    response = client.post(
        "/agent",
        headers={"X-Request-ID": "client-request-123"},
        json={"text": "calc 2+2"},
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "client-request-123"
    assert response.json()["request_id"] == "client-request-123"
    structured = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.getMessage().startswith("{")
    ]
    correlated = [
        event
        for event in structured
        if event.get("request_id") == "client-request-123"
    ]
    event_names = {event["event"] for event in correlated}
    assert "http.request.started" in event_names
    assert "agent.tool.executed" in event_names
    assert "http.request.completed" in event_names


def test_invalid_request_id_is_replaced_with_generated_identifier():
    client, _ = make_client()

    response = client.get(
        "/health",
        headers={"X-Request-ID": "bad value with spaces"},
    )

    assert response.status_code == 200
    generated = response.headers["X-Request-ID"]
    assert generated != "bad value with spaces"
    assert len(generated) == 32


def test_unknown_route_uses_the_same_error_envelope():
    client, _ = make_client()

    response = client.get("/missing")

    assert response.status_code == 404
    assert error_payload(response)["code"] == "NOT_FOUND"


def test_unexpected_exception_returns_generic_500_and_keeps_log_context(caplog):
    class ExplodingModel(StubModel):
        async def generate(self, messages, tools=None):
            raise RuntimeError("private failure detail")

    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=ExplodingModel(ModelResponse(content="unused")),
    )
    client = TestClient(application, raise_server_exceptions=False)
    caplog.set_level(logging.ERROR)

    response = client.post(
        "/agent",
        headers={"X-Request-ID": "explode-123"},
        json={"text": "hello"},
    )

    assert response.status_code == 500
    assert error_payload(response)["code"] == "INTERNAL_ERROR"
    assert "private failure detail" not in response.text
    assert any("explode-123" in record.getMessage() for record in caplog.records)
