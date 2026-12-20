import asyncio
import math

import httpx
import pytest

from app.core.config import Settings
from app.models.base import Message, ModelConfigurationError
from app.models.openai_compat import OpenAICompatibleClient


def build_client(**overrides):
    values = {
        "api_key": "test-placeholder",
        "base_url": "https://provider.example/v1",
        "model_name": "example-model",
    }
    values.update(overrides)
    return OpenAICompatibleClient(**values)


INVALID_TIMEOUTS = [
    -1,
    0,
    math.nan,
    math.inf,
    -math.inf,
    True,
    False,
    "5",
    None,
    10**400,
]
INVALID_MAX_ATTEMPTS = [True, False, 0, 6, 2.5, 3.0, "3", None, math.nan]
INVALID_BACKOFFS = [-0.1, 10.1, math.nan, math.inf, True, "1", None]


@pytest.mark.parametrize("value", INVALID_TIMEOUTS)
def test_client_rejects_invalid_timeout(value):
    with pytest.raises(ModelConfigurationError, match="timeout"):
        build_client(timeout_seconds=value)


@pytest.mark.parametrize("value", INVALID_TIMEOUTS)
def test_settings_rejects_invalid_timeout(value):
    with pytest.raises(ValueError, match="model_timeout_seconds"):
        Settings(model_timeout_seconds=value)


@pytest.mark.parametrize("value", INVALID_MAX_ATTEMPTS)
def test_client_rejects_invalid_max_attempts(value):
    with pytest.raises(ModelConfigurationError, match="max_attempts"):
        build_client(max_attempts=value)


@pytest.mark.parametrize("value", INVALID_MAX_ATTEMPTS)
def test_settings_rejects_invalid_max_attempts(value):
    with pytest.raises(ValueError, match="model_max_attempts"):
        Settings(model_max_attempts=value)


@pytest.mark.parametrize("value", INVALID_BACKOFFS)
def test_client_rejects_invalid_retry_backoff(value):
    with pytest.raises(
        ModelConfigurationError, match="retry_backoff_seconds"
    ):
        build_client(retry_backoff_seconds=value)


@pytest.mark.parametrize("value", INVALID_BACKOFFS)
def test_settings_rejects_invalid_retry_backoff(value):
    with pytest.raises(
        ValueError, match="model_retry_backoff_seconds"
    ):
        Settings(model_retry_backoff_seconds=value)


def test_client_accepts_boundary_and_int_values():
    client = build_client(
        timeout_seconds=5,
        max_attempts=5,
        retry_backoff_seconds=10,
    )
    assert client.max_attempts == 5
    assert isinstance(client.max_attempts, int)
    assert client.retry_backoff_seconds == 10.0
    assert isinstance(client.retry_backoff_seconds, float)

    client = build_client(
        timeout_seconds=0.001,
        max_attempts=1,
        retry_backoff_seconds=0,
    )
    assert client.max_attempts == 1
    assert client.retry_backoff_seconds == 0.0


def test_settings_accepts_and_normalizes_int_values():
    settings = Settings(
        model_timeout_seconds=5,
        model_max_attempts=2,
        model_retry_backoff_seconds=1,
    )
    assert settings.model_timeout_seconds == 5.0
    assert isinstance(settings.model_timeout_seconds, float)
    assert settings.model_retry_backoff_seconds == 1.0
    assert isinstance(settings.model_retry_backoff_seconds, float)


def test_client_forwards_validated_timeout_to_httpx():
    captured = {}

    def handler(request):
        captured.update(request.extensions["timeout"])
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "ok",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {},
            },
        )

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as http_client:
            client = build_client(
                timeout_seconds=5,
                http_client=http_client,
            )
            return await client.generate(
                [Message(role="user", content="hello")]
            )

    response = asyncio.run(exercise())
    assert response.content == "ok"
    assert captured["read"] == 5.0
