import asyncio
import json

import httpx
import pytest

from app.models.base import Message, ModelResponseError
from app.models.openai_compat import (
    MAX_JSON_INTEGER_DIGITS,
    OpenAICompatibleClient,
)


def run(coroutine):
    return asyncio.run(coroutine)


def generate(handler):
    calls = []

    def counting_handler(request):
        calls.append(request)
        return handler(request)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(counting_handler)
        ) as http_client:
            client = OpenAICompatibleClient(
                api_key="test-key",
                base_url="https://provider.example/v1",
                model_name="example-model",
                max_attempts=3,
                retry_backoff_seconds=0,
                http_client=http_client,
            )
            return await client.generate(
                [Message(role="user", content="hello")]
            )

    return exercise(), calls


def arguments_response(arguments: str) -> httpx.Response:
    # Built as raw text: the payloads under test are not valid JSON,
    # so they cannot be produced through a JSON encoder.
    body = (
        '{"choices":[{"message":{"role":"assistant","content":null,'
        '"tool_calls":[{"id":"call-1","type":"function","function":'
        '{"name":"example_tool","arguments":'
        + json.dumps(arguments)
        + '}}]},"finish_reason":"tool_calls"}],"usage":{}}'
    )
    return httpx.Response(
        200,
        content=body.encode(),
        headers={"content-type": "application/json"},
    )


def assert_classified(exercise, calls):
    with pytest.raises(ModelResponseError) as excinfo:
        run(exercise)
    assert excinfo.value.code == "MODEL_OUTPUT_INVALID"
    assert excinfo.value.retryable is False
    # A non-retryable classification is never retried.
    assert len(calls) == 1


def test_oversized_integer_in_tool_arguments_is_classified():
    # Beyond the interpreter's int-string conversion limit this used
    # to escape as a bare ValueError, not a JSONDecodeError.
    arguments = '{"value":' + "9" * 5000 + "}"
    exercise, calls = generate(
        lambda request: arguments_response(arguments)
    )
    assert_classified(exercise, calls)


def test_integer_digit_cap_boundary_in_tool_arguments():
    at_cap = '{"value":' + "9" * MAX_JSON_INTEGER_DIGITS + "}"
    exercise, calls = generate(lambda request: arguments_response(at_cap))
    response = run(exercise)
    assert response.tool_calls[0].arguments["value"] == int(
        "9" * MAX_JSON_INTEGER_DIGITS
    )
    assert len(calls) == 1

    over_cap = '{"value":' + "9" * (MAX_JSON_INTEGER_DIGITS + 1) + "}"
    exercise, calls = generate(
        lambda request: arguments_response(over_cap)
    )
    assert_classified(exercise, calls)


@pytest.mark.parametrize(
    "arguments",
    [
        '{"value":NaN}',
        '{"value":Infinity}',
        '{"value":-Infinity}',
        '{"nested":{"values":[1.5,NaN]}}',
        # A legal JSON number literal that overflows float range.
        '{"value":1e999}',
        '{"value":-1e999}',
    ],
)
def test_non_finite_numbers_in_tool_arguments_are_rejected(arguments):
    exercise, calls = generate(
        lambda request: arguments_response(arguments)
    )
    assert_classified(exercise, calls)


def test_non_finite_literal_in_response_body_is_rejected():
    body = (
        b'{"choices":[{"message":{"role":"assistant",'
        b'"content":"ok"},"finish_reason":"stop"}],'
        b'"usage":{"prompt_tokens":NaN}}'
    )
    exercise, calls = generate(
        lambda request: httpx.Response(
            200,
            content=body,
            headers={"content-type": "application/json"},
        )
    )
    assert_classified(exercise, calls)


def test_ordinary_numbers_in_tool_arguments_still_parse():
    arguments = (
        '{"count":123456789012345678901234567890,'
        '"ratio":1.5e300,"small":-2.5e-10,"zero":0}'
    )
    exercise, calls = generate(
        lambda request: arguments_response(arguments)
    )
    response = run(exercise)
    assert response.tool_calls[0].arguments == {
        "count": 123456789012345678901234567890,
        "ratio": 1.5e300,
        "small": -2.5e-10,
        "zero": 0,
    }
    assert len(calls) == 1
