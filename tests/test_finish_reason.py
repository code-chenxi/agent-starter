"""finish_reason length/content_filter must not pass as complete.

Regression coverage for issue #251: partial content was returned,
persisted, and streamed as a finished answer because
``_parse_response`` ignored ``finish_reason``.
"""

import asyncio

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.agent.loop import AgentLoop
from app.agent.runtime import AgentModelCallError
from app.api.sse import parse_sse
from app.core.config import Settings
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelContentFilteredError,
    ModelOutputTruncatedError,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
    ToolSchema,
)
from app.models.openai_compat import OpenAICompatibleClient
from app.tools.registry import build_default_registry

USAGE = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}


def body(finish_reason, message=None, usage=USAGE):
    choice = {"message": message if message is not None else {"content": "partial ans"}}
    if finish_reason is not _MISSING:
        choice["finish_reason"] = finish_reason
    return {"choices": [choice], "usage": usage}


class _Missing:
    pass


_MISSING = _Missing()


@pytest.mark.parametrize(
    ("finish_reason", "error_type", "code"),
    [
        ("length", ModelOutputTruncatedError, "MODEL_OUTPUT_TRUNCATED"),
        ("content_filter", ModelContentFilteredError, "MODEL_CONTENT_FILTERED"),
    ],
)
def test_partial_content_is_rejected_with_distinct_code(
    finish_reason, error_type, code
):
    with pytest.raises(error_type) as captured:
        OpenAICompatibleClient._parse_response(body(finish_reason))
    assert captured.value.code == code
    assert captured.value.retryable is False
    assert captured.value.finish_reason == finish_reason
    # The call consumed tokens; usage rides along for accounting.
    assert captured.value.usage == ModelUsage(**USAGE)
    assert "partial ans" not in str(captured.value)


@pytest.mark.parametrize("finish_reason", ["length", "content_filter"])
def test_truncated_or_filtered_tool_calls_are_not_executable(finish_reason):
    message = {
        "content": None,
        "tool_calls": [
            {
                "id": "call_1",
                "function": {"name": "calculator", "arguments": '{"expr":"6*7"}'},
            }
        ],
    }
    with pytest.raises(ModelResponseError):
        OpenAICompatibleClient._parse_response(body(finish_reason, message))


@pytest.mark.parametrize("finish_reason", ["length", "content_filter"])
def test_empty_filtered_or_truncated_message_reports_real_cause(finish_reason):
    with pytest.raises(ModelResponseError) as captured:
        OpenAICompatibleClient._parse_response(
            body(finish_reason, {"content": None})
        )
    assert captured.value.code in {
        "MODEL_OUTPUT_TRUNCATED",
        "MODEL_CONTENT_FILTERED",
    }


def test_malformed_usage_never_masks_finish_reason_error():
    with pytest.raises(ModelOutputTruncatedError) as captured:
        OpenAICompatibleClient._parse_response(
            body("length", usage={"prompt_tokens": "many"})
        )
    assert captured.value.usage is None


@pytest.mark.parametrize(
    "finish_reason", ["stop", "tool_calls", "function_call", None, _MISSING]
)
def test_complete_finish_reasons_are_accepted(finish_reason):
    response = OpenAICompatibleClient._parse_response(body(finish_reason))
    assert response.content == "partial ans"
    expected = None if finish_reason is _MISSING else finish_reason
    assert response.finish_reason == expected


@pytest.mark.parametrize("finish_reason", ["insufficient_system_resource", "abort", ""])
def test_unrecognized_finish_reason_is_not_guessed_complete(finish_reason):
    with pytest.raises(ModelResponseError) as captured:
        OpenAICompatibleClient._parse_response(body(finish_reason))
    assert captured.value.code == "MODEL_OUTPUT_INVALID"


def test_non_string_finish_reason_is_rejected():
    with pytest.raises(ModelResponseError, match="finish_reason"):
        OpenAICompatibleClient._parse_response(body(42))


@pytest.mark.parametrize("finish_reason", ["length", "content_filter", "weird"])
def test_model_response_contract_rejects_incomplete_finish(finish_reason):
    with pytest.raises(ValidationError):
        ModelResponse(content="partial ans", finish_reason=finish_reason)


def test_total_tokens_larger_than_components_is_preserved():
    # Some providers count additional token classes in the total;
    # it is preserved as reported instead of being "corrected".
    response = OpenAICompatibleClient._parse_response(
        body(
            "stop",
            usage={"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 999},
        )
    )
    assert response.usage.total_tokens == 999
    # Missing total is derived; smaller-than-components is invalid.
    assert ModelUsage(prompt_tokens=10, completion_tokens=5).total_tokens == 15
    with pytest.raises(ValidationError):
        ModelUsage(prompt_tokens=10, completion_tokens=5, total_tokens=3)


class TruncatedModel(ModelClient):
    mode = "real"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        raise ModelOutputTruncatedError(
            "model output was truncated (finish_reason=length)",
            usage=ModelUsage(**USAGE),
            finish_reason="length",
        )


def test_loop_counts_rejected_call_usage_and_model_call():
    loop = AgentLoop(TruncatedModel(), build_default_registry())

    async def exercise():
        async for _event in loop.stream("hello"):
            pass

    with pytest.raises(AgentModelCallError) as captured:
        asyncio.run(exercise())
    result = captured.value.result
    assert result.usage == ModelUsage(**USAGE)
    assert result.model_calls == 1
    assert result.content is None


def make_client():
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=TruncatedModel(),
    )
    return TestClient(application)


def test_http_and_sse_surface_the_same_truncated_code():
    client = make_client()

    response = client.post("/agent", json={"text": "hello"})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "MODEL_OUTPUT_TRUNCATED"
    assert "partial ans" not in response.text

    stream = client.post("/agent/stream", json={"text": "hello"})
    assert stream.status_code == 200
    events = parse_sse(stream.text)
    error_events = [data for name, data in events if name == "error"]
    done_events = [data for name, data in events if name == "done"]
    token_events = [data for name, data in events if name == "token"]
    assert error_events[0]["error"]["code"] == "MODEL_OUTPUT_TRUNCATED"
    assert done_events[0]["ok"] is False
    assert token_events == []
    assert "partial ans" not in stream.text
    # Failed run still accounts for the consumed tokens.
    result = done_events[0]["result"]
    assert result["usage"] == USAGE
    assert result["model_calls"] == 1
