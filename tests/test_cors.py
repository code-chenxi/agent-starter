"""Optional CORS allowlist for browser clients."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import MAX_CORS_ORIGINS, Settings, validate_cors_origins
from app.core.cors import CorsMiddleware
from app.main import create_app
from app.models.mock import MockModelClient

ALLOWED = "https://app.example.com"
DISALLOWED = "https://evil.example.com"
TOKEN = "cors-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def make_client(tmp_path, **settings_kwargs):
    settings_kwargs.setdefault("model_mode", "mock")
    settings_kwargs.setdefault(
        "database_path", str(tmp_path / "agent.db")
    )
    app = create_app(
        Settings(**settings_kwargs),
        model_client=MockModelClient(),
    )
    return TestClient(app, raise_server_exceptions=False)


def preflight(client, origin=ALLOWED, method="POST", headers=None,
              path="/conversations"):
    request_headers = {
        "Origin": origin,
        "Access-Control-Request-Method": method,
    }
    if headers is not None:
        request_headers["Access-Control-Request-Headers"] = headers
    return client.options(path, headers=request_headers)


# --- Settings / validation ----------------------------------------------


def test_cors_defaults_to_disabled_and_blank_means_disabled():
    assert Settings().cors_origins == ()
    assert Settings.from_env({}).cors_origins == ()
    assert (
        Settings.from_env({"AGENT_CORS_ORIGINS": ""}).cors_origins
        == ()
    )
    assert (
        Settings.from_env({"AGENT_CORS_ORIGINS": "  "}).cors_origins
        == ()
    )
    assert Settings(cors_origins=[]).cors_origins == ()


def test_cors_origins_from_env_are_normalized_and_deduplicated():
    settings = Settings.from_env(
        {
            "AGENT_CORS_ORIGINS": (
                " https://App.Example.COM:443/ ,"
                "http://localhost:5173,"
                "https://app.example.com,"
                "http://127.0.0.1:80"
            )
        }
    )
    # Scheme/host lowercased, lone "/" dropped, default ports
    # dropped, duplicates removed: entries byte-match the
    # serialized Origin browsers send.
    assert settings.cors_origins == (
        "https://app.example.com",
        "http://localhost:5173",
        "http://127.0.0.1",
    )


def test_cors_origins_direct_construction_forms():
    assert Settings(
        cors_origins=[ALLOWED, "http://localhost:5173"]
    ).cors_origins == (ALLOWED, "http://localhost:5173")
    assert Settings(cors_origins=ALLOWED).cors_origins == (ALLOWED,)
    assert validate_cors_origins(
        ["http://[0:0:0:0:0:0:0:1]:8000"]
    ) == ("http://[::1]:8000",)
    # Internationalized hosts are punycoded, as browsers send them.
    assert validate_cors_origins(["https://münchen.example"]) == (
        "https://xn--mnchen-3ya.example",
    )


@pytest.mark.parametrize(
    "value",
    [
        # Wildcards can never combine with credentialed responses.
        "*",
        "https://*.example.com",
        f"{ALLOWED},*",
        # Opaque origin: any sandboxed/file document sends it.
        "null",
        "NULL",
        # Not an exact http(s) origin.
        "ftp://app.example.com",
        "app.example.com",
        "//app.example.com",
        "https://",
        "https://app.example.com/path",
        "https://app.example.com?next=/",
        "https://app.example.com#fragment",
        "https://user@app.example.com",
        "https://app.example.com:0",
        "https://app.example.com:99999",
        "https://app.example.com:notaport",
        "https://999.1.1.1",
        "http://0x7f.1",
        "http://[fe80::1%25eth0]:8000",
        "https://app.example.com..",
        "http://::1",
        "https://exa mple.com",
        "https://app.example.com\\@evil.example.com",
        # Empty entries are typos, not separators to skip.
        f"{ALLOWED},",
        f",{ALLOWED}",
        f"{ALLOWED},,{ALLOWED}",
    ],
)
def test_cors_origins_reject_dangerous_or_malformed_entries(value):
    with pytest.raises(ValueError, match="cors_origins"):
        Settings(cors_origins=value)
    with pytest.raises(ValueError, match="cors_origins"):
        Settings.from_env({"AGENT_CORS_ORIGINS": value})


def test_cors_validation_errors_never_echo_the_value():
    secret = "do-not-echo-this"
    with pytest.raises(ValueError) as caught:
        Settings(
            cors_origins=f"https://user:{secret}@app.example.com"
        )
    assert secret not in str(caught.value)


def test_cors_origins_count_is_capped():
    origins = [
        f"https://app{index}.example.com"
        for index in range(MAX_CORS_ORIGINS)
    ]
    assert len(Settings(cors_origins=origins).cors_origins) == (
        MAX_CORS_ORIGINS
    )
    with pytest.raises(ValueError, match="cors_origins"):
        Settings(cors_origins=[*origins, "https://one-more.example.com"])


@pytest.mark.parametrize("value", [123, True, [123], [None], {ALLOWED}])
def test_cors_origins_reject_non_string_forms(value):
    with pytest.raises(ValueError, match="cors_origins"):
        Settings(cors_origins=value)


def test_cors_middleware_direct_construction_is_validated():
    async def inner(scope, receive, send):  # pragma: no cover
        raise AssertionError("not called")

    middleware = CorsMiddleware(inner, allow_origins=ALLOWED)
    assert middleware.allowlisted_origins == (ALLOWED,)
    # The wildcard-plus-credentials combination is unrepresentable
    # even bypassing Settings.
    with pytest.raises(ValueError, match="wildcards"):
        CorsMiddleware(inner, allow_origins=["*"])
    with pytest.raises(ValueError, match="at least one"):
        CorsMiddleware(inner, allow_origins="")


# --- Disabled by default -------------------------------------------------


def test_no_cors_headers_when_disabled(tmp_path):
    client = make_client(tmp_path)

    actual = client.get("/health", headers={"Origin": ALLOWED})
    assert actual.status_code == 200
    assert not any(
        name.startswith("access-control-")
        for name in actual.headers
    )

    # A preflight-shaped request is just an OPTIONS the router
    # does not serve; nothing answers it as CORS.
    response = preflight(client)
    assert response.status_code == 405
    assert "access-control-allow-origin" not in response.headers


# --- Preflight ------------------------------------------------------------


def test_allowed_preflight(tmp_path):
    client = make_client(tmp_path, cors_origins=ALLOWED)

    response = preflight(
        client, headers="authorization, content-type, x-request-id"
    )

    assert response.status_code == 200
    # Exact origin echoed, never "*", with credentials.
    assert response.headers["access-control-allow-origin"] == ALLOWED
    assert response.headers["access-control-allow-credentials"] == "true"
    methods = response.headers["access-control-allow-methods"]
    for method in ("GET", "HEAD", "POST", "PATCH", "DELETE"):
        assert method in methods
    allowed_headers = response.headers[
        "access-control-allow-headers"
    ].lower()
    for header in ("authorization", "content-type", "x-request-id"):
        assert header in allowed_headers
    assert response.headers["access-control-max-age"] == "600"
    assert "Origin" in response.headers["vary"]


@pytest.mark.parametrize(
    "kwargs,expected_allow_origin",
    [
        # Disallowed origin: no allow-origin at all.
        ({"origin": DISALLOWED}, None),
        # Allowlisted origin but a method/header outside the
        # advertised lists: preflight still fails (400) and the
        # browser blocks, because the requested method/header is
        # not in the allow lists it checks against.
        ({"method": "PUT"}, ALLOWED),
        ({"headers": "x-not-allowed"}, ALLOWED),
    ],
)
def test_disallowed_preflight_fails(
    tmp_path, kwargs, expected_allow_origin
):
    client = make_client(tmp_path, cors_origins=ALLOWED)

    response = preflight(client, **kwargs)

    assert response.status_code == 400
    assert (
        response.headers.get("access-control-allow-origin")
        == expected_allow_origin
    )
    if "method" in kwargs:
        assert "PUT" not in response.headers[
            "access-control-allow-methods"
        ]
    if "headers" in kwargs:
        assert "x-not-allowed" not in response.headers[
            "access-control-allow-headers"
        ].lower()


def test_preflight_needs_no_token_and_consumes_no_quota(tmp_path):
    # Auth and a 1/minute limit both on: the preflight (which by
    # design carries no Authorization) still succeeds, and the
    # one quota slot remains for the actual request.
    client = make_client(
        tmp_path,
        cors_origins=ALLOWED,
        api_token=TOKEN,
        rate_limit_per_minute=1,
    )

    assert preflight(client, headers="authorization").status_code == 200

    actual = client.get(
        "/conversations", headers={**AUTH, "Origin": ALLOWED}
    )
    assert actual.status_code == 200
    assert actual.headers["access-control-allow-origin"] == ALLOWED


# --- Actual requests ------------------------------------------------------


def test_allowed_actual_request_carries_cors_headers(tmp_path):
    client = make_client(tmp_path, cors_origins=ALLOWED)

    response = client.get(
        "/conversations", headers={"Origin": ALLOWED}
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED
    assert response.headers["access-control-allow-credentials"] == "true"
    exposed = response.headers["access-control-expose-headers"]
    for header in ("X-Request-ID", "Retry-After", "Content-Disposition"):
        assert header in exposed
    assert "Origin" in response.headers["vary"]
    assert response.headers["x-request-id"]


def test_disallowed_actual_request_gets_no_allow_origin(tmp_path):
    # CORS is not authorization: the request executes, the
    # browser just cannot read the response.
    client = make_client(tmp_path, cors_origins=ALLOWED)

    response = client.get(
        "/conversations", headers={"Origin": DISALLOWED}
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_request_without_origin_is_unaffected(tmp_path):
    client = make_client(tmp_path, cors_origins=ALLOWED)

    response = client.get("/conversations")

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_unauthorized_response_carries_cors_headers(tmp_path):
    # CORS wraps auth, so a browser client can read the 401
    # envelope instead of an opaque network failure; the 401
    # still consumes no rate-limit quota (auth inside CORS,
    # outside the limiter).
    client = make_client(
        tmp_path,
        cors_origins=ALLOWED,
        api_token=TOKEN,
        rate_limit_per_minute=1,
    )

    rejected = client.get(
        "/conversations", headers={"Origin": ALLOWED}
    )
    assert rejected.status_code == 401
    assert rejected.json()["error"]["code"] == "UNAUTHORIZED"
    assert rejected.headers["access-control-allow-origin"] == ALLOWED

    allowed = client.get(
        "/conversations", headers={**AUTH, "Origin": ALLOWED}
    )
    assert allowed.status_code == 200


def test_rate_limited_response_carries_cors_headers(tmp_path):
    client = make_client(
        tmp_path,
        cors_origins=ALLOWED,
        api_token=TOKEN,
        rate_limit_per_minute=1,
    )
    headers = {**AUTH, "Origin": ALLOWED}
    assert client.get("/conversations", headers=headers).status_code == 200

    limited = client.get("/conversations", headers=headers)

    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert limited.headers["access-control-allow-origin"] == ALLOWED
    assert limited.headers["retry-after"]
    assert "Retry-After" in limited.headers[
        "access-control-expose-headers"
    ]


def test_health_actual_request_carries_cors_headers(tmp_path):
    # /health stays public; an allowlisted browser origin may
    # also read it.
    client = make_client(
        tmp_path, cors_origins=ALLOWED, api_token=TOKEN
    )

    response = client.get("/health", headers={"Origin": ALLOWED})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED


def test_non_preflight_options_still_requires_auth(tmp_path):
    # OPTIONS without Access-Control-Request-Method is an actual
    # request, not a preflight: CORS does not exempt it.
    client = make_client(
        tmp_path, cors_origins=ALLOWED, api_token=TOKEN
    )

    response = client.options(
        "/conversations", headers={"Origin": ALLOWED}
    )

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == ALLOWED


def test_preflight_is_counted_by_metrics(tmp_path):
    # Metrics is outermost: a preflight is a counted response
    # even though it never reaches auth, the limiter, or routing.
    client = make_client(tmp_path, cors_origins=ALLOWED)

    assert preflight(client).status_code == 200

    snapshot = client.get("/metrics").json()
    assert snapshot["requests"]["total"] == 1
    assert snapshot["requests"]["by_status"] == {"200": 1}
