import asyncio
import json

import httpx
import pytest

from app.models.base import Message, ModelResponseError
from app.models.openai_compat import OpenAICompatibleClient

# Far beyond the JSON parser's recursion limit, yet the encoded
# payloads stay well under the default 4 MiB response size limit,
# so only the nesting depth can reject them.
DEPTH = 100_000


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
                api_key="test-placeholder",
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


def assert_classified(exercise, calls):
    with pytest.raises(ModelResponseError) as excinfo:
        run(exercise)
    assert excinfo.value.code == "MODEL_OUTPUT_INVALID"
    assert excinfo.value.retryable is False
    assert "nested too deeply" in str(excinfo.value)
    # The huge recursion traceback is not retained as the cause,
    # and a non-retryable classification is never retried.
    assert excinfo.value.__cause__ is None
    assert len(calls) == 1


def test_deeply_nested_response_body_is_classified():
    body = ("[" * DEPTH + "]" * DEPTH).encode()
    exercise, calls = generate(
        lambda request: httpx.Response(
            200,
            content=body,
            headers={"content-type": "application/json"},
        )
    )
    assert_classified(exercise, calls)


def test_deep_nesting_inside_valid_envelope_is_classified():
    body = (
        '{"choices":[{"message":{"role":"assistant",'
        '"content":"ok","extra":'
        + "[" * DEPTH
        + "]" * DEPTH
        + '},"finish_reason":"stop"}],"usage":{}}'
    ).encode()
    exercise, calls = generate(
        lambda request: httpx.Response(
            200,
            content=body,
            headers={"content-type": "application/json"},
        )
    )
    assert_classified(exercise, calls)


def test_deeply_nested_tool_arguments_are_classified():
    arguments = '{"a":' * DEPTH + "1" + "}" * DEPTH
    payload = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {
                                "name": "example_tool",
                                "arguments": arguments,
                            },
                        }
                    ],
                },
                "finish_reason": "tool_calls",
            }
        ],
        "usage": {},
    }
    exercise, calls = generate(
        lambda request: httpx.Response(200, json=payload)
    )
    assert_classified(exercise, calls)


def test_normal_tool_arguments_still_parse():
    payload = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {
                                "name": "example_tool",
                                "arguments": json.dumps(
                                    {"nested": {"values": [1, 2, 3]}}
                                ),
                            },
                        }
                    ],
                },
                "finish_reason": "tool_calls",
            }
        ],
        "usage": {},
    }
    exercise, calls = generate(
        lambda request: httpx.Response(200, json=payload)
    )
    response = run(exercise)
    assert response.tool_calls[0].arguments == {
        "nested": {"values": [1, 2, 3]}
    }
    assert len(calls) == 1
