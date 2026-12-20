import asyncio
import json
import logging

import httpx
import pytest

from app.core.config import Settings
from app.models.base import (
    Message,
    ModelConfigurationError,
    ModelProviderError,
    ModelResponseError,
    ModelTimeoutError,
    ModelTransientError,
)
from app.models.factory import build_model_client
from app.models.openai_compat import OpenAICompatibleClient


def run(coroutine):
    return asyncio.run(coroutine)


def success_payload(content: str = "ok") -> dict:
    return {
        "choices": [{"message": {"role": "assistant", "content": content}}],
        "usage": {
            "prompt_tokens": 5,
            "completion_tokens": 2,
            "total_tokens": 7,
        },
    }


def make_client(handler, **overrides):
    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    values = {
        "api_key": "test-placeholder",
        "base_url": "https://provider.example/v1",
        "model_name": "example-model",
        "timeout_seconds": 2.5,
        "max_attempts": 3,
        "retry_backoff_seconds": 0,
        "http_client": http_client,
    }
    values.update(overrides)
    return OpenAICompatibleClient(**values), http_client


def test_retry_settings_are_validated_and_forwarded():
    settings = Settings.from_env(
        {
            "AGENT_MODEL_MODE": "real",
            "AGENT_MODEL_API_KEY": "test-placeholder",
            "AGENT_MODEL_MAX_ATTEMPTS": "4",
            "AGENT_MODEL_RETRY_BACKOFF_SECONDS": "0.5",
        }
    )
    client = build_model_client(settings)

    assert settings.model_max_attempts == 4
    assert settings.model_retry_backoff_seconds == 0.5
    assert client.max_attempts == 4
    assert client.retry_backoff_seconds == 0.5


def test_retry_settings_reject_invalid_client_values():
    with pytest.raises(ModelConfigurationError, match="max_attempts"):
        OpenAICompatibleClient(
            api_key="test-placeholder",
            base_url="https://provider.example/v1",
            model_name="example-model",
            max_attempts=0,
        )
    with pytest.raises(ModelConfigurationError, match="retry_backoff_seconds"):
        OpenAICompatibleClient(
            api_key="test-placeholder",
            base_url="https://provider.example/v1",
            model_name="example-model",
            retry_backoff_seconds=-1,
        )


def test_transient_failure_retries_then_succeeds_with_request_timeout(caplog):
    caplog.set_level(logging.WARNING, logger="app.models.openai_compat")
    calls = []
    captured_timeout = {}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        captured_timeout.update(request.extensions["timeout"])
        if len(calls) < 3:
            return httpx.Response(503, json={"error": {"message": "private"}})
        return httpx.Response(200, json=success_payload())

    async def exercise():
        client, http_client = make_client(handler)
        try:
            return await client.generate([Message(role="user", content="hello")])
        finally:
            await http_client.aclose()

    response = run(exercise())

    assert response.content == "ok"
    assert len(calls) == 3
    assert captured_timeout["read"] == 2.5
    retry_events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "app.models.openai_compat"
    ]
    assert [event["attempt"] for event in retry_events] == [2, 3]
    assert all(event["code"] == "MODEL_PROVIDER_UNAVAILABLE" for event in retry_events)
    assert "test-placeholder" not in caplog.text


def test_timeout_retries_then_succeeds():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadTimeout("timed out", request=request)
        return httpx.Response(200, json=success_payload("recovered"))

    async def exercise():
        client, http_client = make_client(handler)
        try:
            return await client.generate([Message(role="user", content="hello")])
        finally:
            await http_client.aclose()

    assert run(exercise()).content == "recovered"
    assert calls == 2


def test_retry_exhaustion_returns_the_last_transient_error():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(503, json={})

    async def exercise():
        client, http_client = make_client(handler, max_attempts=3)
        try:
            await client.generate([Message(role="user", content="hello")])
        finally:
            await http_client.aclose()

    with pytest.raises(ModelTransientError):
        run(exercise())
    assert calls == 3


@pytest.mark.parametrize(
    ("response", "error_type"),
    [
        (httpx.Response(401, json={}), ModelProviderError),
        (
            httpx.Response(
                200,
                json={"choices": [{"message": {"content": None}}]},
            ),
            ModelResponseError,
        ),
    ],
)
def test_non_retryable_failures_are_not_retried(response, error_type):
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return response

    async def exercise():
        client, http_client = make_client(handler)
        try:
            await client.generate([Message(role="user", content="hello")])
        finally:
            await http_client.aclose()

    with pytest.raises(error_type):
        run(exercise())
    assert calls == 1


def test_timeout_exhaustion_is_a_model_timeout():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("timed out", request=request)

    async def exercise():
        client, http_client = make_client(handler, max_attempts=2)
        try:
            await client.generate([Message(role="user", content="hello")])
        finally:
            await http_client.aclose()

    with pytest.raises(ModelTimeoutError):
        run(exercise())
    assert calls == 2


def _record_sleeps(monkeypatch):
    delays = []

    async def fake_sleep(delay):
        delays.append(delay)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return delays


def _flaky_handler(first_response, calls):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return first_response
        return httpx.Response(200, json=success_payload("recovered"))

    return handler


def _generate(handler, **overrides):
    async def exercise():
        client, http_client = make_client(handler, **overrides)
        try:
            return await client.generate(
                [Message(role="user", content="hello")]
            )
        finally:
            await http_client.aclose()

    return run(exercise())


def test_retry_after_seconds_floor_the_retry_delay(monkeypatch):
    delays = _record_sleeps(monkeypatch)
    calls = []
    handler = _flaky_handler(
        httpx.Response(429, json={}, headers={"Retry-After": "2"}),
        calls,
    )

    response = _generate(handler, retry_backoff_seconds=0.01)

    assert response.content == "recovered"
    assert len(calls) == 2
    assert delays == [2.0]


def test_retry_after_http_date_is_honored(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime

    delays = _record_sleeps(monkeypatch)
    calls = []
    retry_at = format_datetime(
        datetime.now(timezone.utc) + timedelta(seconds=3),
        usegmt=True,
    )
    handler = _flaky_handler(
        httpx.Response(503, json={}, headers={"Retry-After": retry_at}),
        calls,
    )

    response = _generate(handler, retry_backoff_seconds=0.01)

    assert response.content == "recovered"
    assert len(delays) == 1
    assert 1.0 < delays[0] <= 3.0


def test_configured_backoff_wins_when_larger_than_retry_after(monkeypatch):
    delays = _record_sleeps(monkeypatch)
    calls = []
    handler = _flaky_handler(
        httpx.Response(429, json={}, headers={"Retry-After": "1"}),
        calls,
    )

    _generate(handler, retry_backoff_seconds=5)

    assert delays == [5]


def test_retry_after_beyond_cap_raises_without_retrying(monkeypatch):
    delays = _record_sleeps(monkeypatch)
    calls = []
    handler = _flaky_handler(
        httpx.Response(429, json={}, headers={"Retry-After": "3600"}),
        calls,
    )

    with pytest.raises(ModelTransientError) as raised:
        _generate(handler, retry_backoff_seconds=0.01)

    assert len(calls) == 1
    assert delays == []
    assert raised.value.retry_after_seconds == 3600.0
    assert raised.value.status_code == 429


@pytest.mark.parametrize("header", ["not-a-date", "-5", ""])
def test_invalid_retry_after_falls_back_to_backoff(monkeypatch, header):
    delays = _record_sleeps(monkeypatch)
    calls = []
    handler = _flaky_handler(
        httpx.Response(503, json={}, headers={"Retry-After": header}),
        calls,
    )

    response = _generate(handler, retry_backoff_seconds=0.25)

    assert response.content == "recovered"
    assert delays == [0.25]


def test_exhausted_retry_exposes_retry_after_on_the_error(monkeypatch):
    _record_sleeps(monkeypatch)
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(
            429, json={}, headers={"Retry-After": "2"}
        )

    with pytest.raises(ModelTransientError) as raised:
        _generate(handler, max_attempts=2, retry_backoff_seconds=0.01)

    assert len(calls) == 2
    assert raised.value.retry_after_seconds == 2.0
