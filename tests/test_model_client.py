import asyncio
import json
import logging

import httpx
import pytest

from app.core.config import Settings
from app.models.base import (
    Message,
    ModelProviderError,
    ModelResponseError,
    ModelTimeoutError,
    ModelTransientError,
    ToolSchema,
)
from app.models.factory import build_model_client
from app.models.mock import MockModelClient
from app.models.openai_compat import OpenAICompatibleClient


def run(coroutine):
    return asyncio.run(coroutine)


def test_mock_client_implements_provider_independent_contract():
    client = MockModelClient()

    first = run(
        client.generate(
            [Message(role="user", content="calc 12*8+5")],
            [ToolSchema(name="calculator", description="", parameters={})],
        )
    )
    assert first.tool_calls[0].name == "calculator"
    assert first.tool_calls[0].arguments == {"expr": "12*8+5"}

    second = run(
        client.generate(
            [
                Message(role="user", content="calc 12*8+5"),
                Message(
                    role="assistant",
                    tool_calls=first.tool_calls,
                ),
                Message(
                    role="tool",
                    tool_call_id=first.tool_calls[0].id,
                    content="101",
                ),
            ]
        )
    )
    assert second.content == "101"
    assert second.tool_calls == []


def test_factory_builds_mock_and_real_clients():
    mock = build_model_client(Settings.from_env({}))
    real = build_model_client(
        Settings.from_env(
            {
                "AGENT_MODEL_MODE": "real",
                "AGENT_MODEL_API_KEY": "test-placeholder",
            }
        )
    )

    assert isinstance(mock, MockModelClient)
    assert isinstance(real, OpenAICompatibleClient)


def test_factory_falls_back_to_mock_when_key_is_missing(caplog):
    caplog.set_level(logging.WARNING, logger="app.models.factory")
    client = build_model_client(Settings.from_env({"AGENT_MODEL_MODE": "real"}))

    assert isinstance(client, MockModelClient)
    assert "falling back" in caplog.text
    assert "AGENT_MODEL_API_KEY" not in caplog.text


def test_openai_compatible_request_and_response_mapping():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers["authorization"]
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_abc",
                                    "type": "function",
                                    "function": {
                                        "name": "calculator",
                                        "arguments": '{"expr":"6*7"}',
                                    },
                                }
                            ],
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 20,
                    "completion_tokens": 8,
                    "total_tokens": 28,
                },
            },
        )

    async def exercise():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as http_client:
            client = OpenAICompatibleClient(
                api_key="test-placeholder",
                base_url="https://provider.example/v1/",
                model_name="example-model",
                http_client=http_client,
            )
            response = await client.generate(
                [Message(role="user", content="calc 6*7")],
                [
                    ToolSchema(
                        name="calculator",
                        description="Evaluate an expression",
                        parameters={"type": "object"},
                    )
                ],
            )
            return response

    response = run(exercise())

    assert captured["url"] == "https://provider.example/v1/chat/completions"
    assert captured["auth"] == "Bearer test-placeholder"
    assert captured["payload"]["model"] == "example-model"
    assert captured["payload"]["messages"] == [
        {"role": "user", "content": "calc 6*7"}
    ]
    assert captured["payload"]["tools"][0]["function"]["name"] == "calculator"
    assert response.tool_calls[0].arguments == {"expr": "6*7"}
    assert response.usage.total_tokens == 28


def test_provider_timeout_is_explicit():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    async def exercise() -> None:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as http_client:
            client = OpenAICompatibleClient(
                api_key="test-placeholder",
                base_url="https://provider.example/v1",
                model_name="example-model",
                http_client=http_client,
            )
            await client.generate([Message(role="user", content="hello")])

    with pytest.raises(ModelTimeoutError, match="timed out"):
        run(exercise())


@pytest.mark.parametrize(
    ("status", "error_type"),
    [
        (429, ModelTransientError),
        (503, ModelTransientError),
        (401, ModelProviderError),
    ],
)
def test_provider_http_errors_are_classified(status, error_type):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"message": "provider detail"}})

    async def exercise() -> None:
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as http_client:
            client = OpenAICompatibleClient(
                api_key="test-placeholder",
                base_url="https://provider.example/v1",
                model_name="example-model",
                http_client=http_client,
            )
            await client.generate([Message(role="user", content="hello")])

    with pytest.raises(error_type, match=str(status)) as captured:
        run(exercise())
    assert "provider detail" not in str(captured.value)


@pytest.mark.parametrize(
    "payload",
    [
        {"choices": []},
        {"choices": [{"message": {"content": None}}]},
        {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_bad",
                                "function": {
                                    "name": "calculator",
                                    "arguments": "not-json",
                                },
                            }
                        ],
                    }
                }
            ]
        },
    ],
)
def test_malformed_provider_payloads_are_rejected(payload):
    with pytest.raises(ModelResponseError):
        OpenAICompatibleClient._parse_response(payload)
