"""Optional per-client request rate limiting."""

import asyncio
import hashlib
import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import MAX_RATE_LIMIT_PER_MINUTE, Settings
from app.core.rate_limit import RateLimitMiddleware
from app.main import create_app
from app.models.mock import MockModelClient

TOKEN = "test-token-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
FINGERPRINT = (
    "api-token:"
    + hashlib.sha256(TOKEN.encode("utf-8")).hexdigest()[:12]
)


def make_app(tmp_path, *, limit=0, api_token=None):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            api_token=api_token,
            rate_limit_per_minute=limit,
        ),
        model_client=MockModelClient(),
    )


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now


def call_middleware(middleware, *, host="192.0.2.10", port=12345,
                    path="/conversations", headers=()):
    """Run one ASGI http call; return the sent messages."""
    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b""}

    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "headers": list(headers),
        "client": (host, port) if host is not None else None,
    }
    sent = []
    asyncio.run(middleware(scope, receive, send))
    return sent


def make_middleware(clock=None, **kwargs):
    seen = []

    async def inner(scope, receive, send):
        seen.append(scope)
        await send(
            {"type": "http.response.start", "status": 200, "headers": []}
        )
        await send({"type": "http.response.body", "body": b"ok"})

    kwargs.setdefault("limit_per_minute", 2)
    if clock is not None:
        kwargs["clock"] = clock
    return RateLimitMiddleware(inner, **kwargs), seen


def status_of(sent):
    return sent[0]["status"]


def headers_of(sent):
    return {name.decode(): value.decode() for name, value in sent[0]["headers"]}


# --- Settings -----------------------------------------------------------


def test_rate_limit_defaults_to_disabled_and_blank_means_disabled():
    assert Settings().rate_limit_per_minute == 0
    assert Settings.from_env({}).rate_limit_per_minute == 0
    assert (
        Settings.from_env(
            {"AGENT_RATE_LIMIT_PER_MINUTE": ""}
        ).rate_limit_per_minute
        == 0
    )
    assert (
        Settings.from_env(
            {"AGENT_RATE_LIMIT_PER_MINUTE": "  "}
        ).rate_limit_per_minute
        == 0
    )


def test_rate_limit_from_env():
    settings = Settings.from_env({"AGENT_RATE_LIMIT_PER_MINUTE": "60"})
    assert settings.rate_limit_per_minute == 60
    assert (
        Settings(
            rate_limit_per_minute=MAX_RATE_LIMIT_PER_MINUTE
        ).rate_limit_per_minute
        == MAX_RATE_LIMIT_PER_MINUTE
    )


@pytest.mark.parametrize(
    "raw", ["-1", "abc", "1.5", str(MAX_RATE_LIMIT_PER_MINUTE + 1)]
)
def test_rate_limit_env_rejects_invalid_values(raw):
    with pytest.raises(ValueError):
        Settings.from_env({"AGENT_RATE_LIMIT_PER_MINUTE": raw})


@pytest.mark.parametrize("bad", [-1, True, 1.5, "60", None])
def test_rate_limit_direct_construction_rejects_non_integers(bad):
    with pytest.raises(ValueError):
        Settings(rate_limit_per_minute=bad)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"limit_per_minute": 0},
        {"limit_per_minute": -1},
        {"limit_per_minute": True},
        {"limit_per_minute": 1.5},
        {"limit_per_minute": 2, "window_seconds": 0},
        {"limit_per_minute": 2, "window_seconds": float("nan")},
        {"limit_per_minute": 2, "max_tracked_clients": 0},
    ],
)
def test_middleware_construction_validation(kwargs):
    async def inner(scope, receive, send):
        raise AssertionError("not called")

    with pytest.raises(ValueError):
        RateLimitMiddleware(inner, **kwargs)


# --- Disabled: backward compatible ---------------------------------------


def test_without_limit_nothing_is_throttled(tmp_path):
    application = make_app(tmp_path)
    with TestClient(application) as client:
        for _ in range(30):
            assert client.get("/conversations").status_code == 200


# --- Enabled: quota, envelope, Retry-After -------------------------------


def test_over_limit_is_429_envelope_with_retry_after(tmp_path, caplog):
    application = make_app(tmp_path, limit=3)
    with caplog.at_level(logging.WARNING):
        with TestClient(application) as client:
            for _ in range(3):
                assert client.get("/conversations").status_code == 200
            response = client.get(
                "/conversations",
                headers={"X-Request-ID": "rate-limit-test-1"},
            )
    assert response.status_code == 429
    error = response.json()["error"]
    assert error["code"] == "RATE_LIMITED"
    assert error["request_id"] == "rate-limit-test-1"
    assert response.headers["x-request-id"] == "rate-limit-test-1"
    retry_after = int(response.headers["retry-after"])
    assert 1 <= retry_after <= 60
    # The client address appears in neither the body nor the log.
    assert "testclient" not in response.text
    assert "testclient" not in caplog.text
    assert "http.request.rate_limited" in caplog.text


def test_health_is_exempt_but_health_slash_is_not(tmp_path):
    application = make_app(tmp_path, limit=1)
    with TestClient(application) as client:
        assert client.get("/conversations").status_code == 200
        assert client.get("/conversations").status_code == 429
        for _ in range(5):
            assert client.get("/health").status_code == 200
        # Only the exact path is exempt, matching the auth gate.
        assert client.get("/health/").status_code == 429


def test_unknown_paths_count_against_quota(tmp_path):
    application = make_app(tmp_path, limit=1)
    with TestClient(application) as client:
        assert client.get("/no-such-route").status_code == 404
        assert client.get("/conversations").status_code == 429


def test_rotating_unconfigured_token_or_forwarded_for_does_not_reset(
    tmp_path, caplog
):
    # With authentication disabled a presented token means
    # nothing, and X-Forwarded-For is spoofable: neither may
    # mint a fresh bucket for the same client address.
    application = make_app(tmp_path, limit=1)
    with caplog.at_level(logging.WARNING):
        with TestClient(application) as client:
            first = client.get(
                "/conversations",
                headers={
                    "Authorization": "Bearer presented-one",
                    "X-Forwarded-For": "198.51.100.1",
                },
            )
            second = client.get(
                "/conversations",
                headers={
                    "Authorization": "Bearer presented-two",
                    "X-Forwarded-For": "198.51.100.2",
                },
            )
    assert first.status_code == 200
    assert second.status_code == 429
    assert "presented-one" not in second.text
    assert "presented-two" not in second.text
    assert "presented-one" not in caplog.text
    assert "presented-two" not in caplog.text
    assert "198.51.100.1" not in caplog.text


def test_over_limit_rejects_before_body_is_read(tmp_path):
    application = make_app(tmp_path, limit=1)
    oversized = b"x" * (64 * 1024 + 1)
    with TestClient(application) as client:
        assert client.get("/conversations").status_code == 200
        # 429, not the inner middleware's 413: the limiter runs
        # before the body is buffered.
        response = client.post(
            "/agent",
            content=oversized,
            headers={"content-type": "application/json"},
        )
    assert response.status_code == 429


# --- Ordering with authentication ----------------------------------------


def test_unauthenticated_requests_do_not_consume_quota(tmp_path, caplog):
    application = make_app(tmp_path, limit=2, api_token=TOKEN)
    with caplog.at_level(logging.WARNING):
        with TestClient(application) as client:
            for _ in range(5):
                assert client.get("/conversations").status_code == 401
                wrong = client.get(
                    "/conversations",
                    headers={"Authorization": "Bearer wrong-token"},
                )
                assert wrong.status_code == 401
            # The full quota is still available to the real token.
            assert client.get("/conversations", headers=AUTH).status_code == 200
            assert client.get("/conversations", headers=AUTH).status_code == 200
            limited = client.get("/conversations", headers=AUTH)
            # Auth still runs outermost once quota is exhausted:
            # no token is 401, never 429.
            assert client.get("/conversations").status_code == 401
            assert client.get("/health").status_code == 200
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert TOKEN not in limited.text
    assert FINGERPRINT not in limited.text
    assert TOKEN not in caplog.text
    assert FINGERPRINT not in caplog.text
    assert "wrong-token" not in caplog.text


# --- Sliding window semantics (fake clock, direct ASGI) ------------------


def test_sliding_window_and_rejected_requests_do_not_extend_it():
    clock = FakeClock()
    middleware, seen = make_middleware(clock=clock, limit_per_minute=2)

    assert status_of(call_middleware(middleware)) == 200
    clock.now += 30
    assert status_of(call_middleware(middleware)) == 200
    clock.now += 29  # t+59: both requests still in the window
    rejected = call_middleware(middleware)
    assert status_of(rejected) == 429
    assert headers_of(rejected)["retry-after"] == "1"
    body = json.loads(rejected[1]["body"])
    assert body["error"]["code"] == "RATE_LIMITED"
    assert headers_of(rejected)["x-request-id"] == body["error"]["request_id"]
    # Retrying while rejected does not record or extend the wait.
    assert status_of(call_middleware(middleware)) == 429
    clock.now += 1.1  # t+60.1: the first request has slid out
    assert status_of(call_middleware(middleware)) == 200
    # Bucket now holds t+30 and t+60.1; next wait is until t+90.
    rejected = call_middleware(middleware)
    assert status_of(rejected) == 429
    assert headers_of(rejected)["retry-after"] == "30"
    assert len(seen) == 3


def test_clients_have_independent_quotas_and_port_is_ignored():
    clock = FakeClock()
    middleware, _seen = make_middleware(clock=clock, limit_per_minute=1)
    assert status_of(call_middleware(middleware, host="192.0.2.1")) == 200
    assert status_of(call_middleware(middleware, host="192.0.2.2")) == 200
    # Same address, different ephemeral port: same bucket.
    assert (
        status_of(call_middleware(middleware, host="192.0.2.1", port=9999))
        == 429
    )
    # A missing address shares one bucket instead of bypassing.
    assert status_of(call_middleware(middleware, host=None)) == 200
    assert status_of(call_middleware(middleware, host=None)) == 429


def test_configured_token_changes_bucket_identity():
    # Same address, different configured token (e.g. after
    # rotation in a new process): a different bucket key.  The
    # plaintext token is not retained on the middleware.
    clock = FakeClock()
    first, _ = make_middleware(
        clock=clock, limit_per_minute=1, api_token=TOKEN
    )
    second, _ = make_middleware(
        clock=clock, limit_per_minute=1, api_token=TOKEN + "x"
    )
    assert status_of(call_middleware(first)) == 200
    assert status_of(call_middleware(first)) == 429
    assert status_of(call_middleware(second)) == 200
    assert TOKEN not in repr(vars(first))


def test_tracked_clients_are_bounded_with_lru_eviction():
    clock = FakeClock()
    middleware, _seen = make_middleware(
        clock=clock, limit_per_minute=1, max_tracked_clients=2
    )
    assert status_of(call_middleware(middleware, host="192.0.2.1")) == 200
    assert status_of(call_middleware(middleware, host="192.0.2.2")) == 200
    # A third client evicts the least recently active (192.0.2.1).
    assert status_of(call_middleware(middleware, host="192.0.2.3")) == 200
    assert status_of(call_middleware(middleware, host="192.0.2.3")) == 429
    assert status_of(call_middleware(middleware, host="192.0.2.1")) == 200


def test_non_http_scopes_pass_through():
    middleware, seen = make_middleware(limit_per_minute=1)

    async def send(message):
        pass

    async def receive():
        return {"type": "lifespan.startup"}

    for _ in range(3):
        asyncio.run(
            middleware({"type": "lifespan"}, receive, send)
        )
    assert len(seen) == 3


def test_concurrent_requests_admit_exactly_the_limit():
    clock = FakeClock()
    middleware, seen = make_middleware(clock=clock, limit_per_minute=10)

    async def run_all():
        async def one():
            sent = []

            async def send(message):
                sent.append(message)

            async def receive():
                return {"type": "http.request", "body": b""}

            scope = {
                "type": "http",
                "method": "GET",
                "path": "/conversations",
                "headers": [],
                "client": ("192.0.2.10", 12345),
            }
            await middleware(scope, receive, send)
            return sent[0]["status"]

        return await asyncio.gather(*(one() for _ in range(50)))

    statuses = asyncio.run(run_all())
    assert statuses.count(200) == 10
    assert statuses.count(429) == 40
    assert len(seen) == 10
