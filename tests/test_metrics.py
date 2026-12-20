"""In-process runtime metrics endpoint (GET /metrics)."""

import asyncio
import json
import threading

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.base import ModelClient, ModelTransientError
from app.models.mock import MockModelClient
from app.observability.metrics import MetricsMiddleware, MetricsRegistry

TOKEN = "metrics-test-token-0123456789"
AUTH = {"Authorization": f"Bearer {TOKEN}"}

ZERO = {
    "requests": {"total": 0, "by_status": {}, "average_latency_ms": 0.0},
    "agent_runs": {
        "total": 0,
        "succeeded": 0,
        "failed": 0,
        "awaiting_approval": 0,
    },
    "model_calls": {"total": 0},
    "tool_calls": {"total": 0},
    "approvals": {"created": 0, "approved": 0, "rejected": 0},
}


def make_app(tmp_path, *, model=None, api_token=None, limit=0):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            api_token=api_token,
            rate_limit_per_minute=limit,
        ),
        model_client=model or MockModelClient(),
    )


class FailingModel(ModelClient):
    mode = "mock"

    async def generate(self, messages, tools=None):
        raise ModelTransientError("provider unavailable")


# --- Registry unit behavior -------------------------------------------


def test_registry_snapshot_shape_and_average():
    registry = MetricsRegistry()
    assert registry.snapshot() == ZERO

    registry.record_request(200, 10.0)
    registry.record_request(200, 20.0)
    registry.record_request(404, 30.0)
    registry.record_agent_run("succeeded", model_calls=2, tool_calls=1)
    registry.record_agent_run("failed", model_calls=1)
    registry.record_agent_run("awaiting_approval", tool_calls=1)
    registry.record_approval("created")
    registry.record_approval("approved")
    registry.record_approval("rejected")

    assert registry.snapshot() == {
        "requests": {
            "total": 3,
            "by_status": {"200": 2, "404": 1},
            "average_latency_ms": 20.0,
        },
        "agent_runs": {
            "total": 3,
            "succeeded": 1,
            "failed": 1,
            "awaiting_approval": 1,
        },
        "model_calls": {"total": 3},
        "tool_calls": {"total": 2},
        "approvals": {"created": 1, "approved": 1, "rejected": 1},
    }


def test_registry_snapshot_is_detached():
    registry = MetricsRegistry()
    registry.record_request(200, 1.0)
    snapshot = registry.snapshot()
    snapshot["requests"]["total"] = 999
    snapshot["requests"]["by_status"]["200"] = 999
    snapshot["agent_runs"]["total"] = 999
    fresh = registry.snapshot()
    assert fresh["requests"]["total"] == 1
    assert fresh["requests"]["by_status"] == {"200": 1}
    assert fresh["agent_runs"]["total"] == 0


def test_registry_storage_is_bounded():
    registry = MetricsRegistry()
    for _ in range(10_000):
        registry.record_request(200, 1.0)
    snapshot = registry.snapshot()
    assert snapshot["requests"]["total"] == 10_000
    # No per-request samples: one status key, one running average.
    assert snapshot["requests"]["by_status"] == {"200": 10_000}
    assert snapshot["requests"]["average_latency_ms"] == 1.0
    # Even every valid status code is a bounded key set.
    for status in range(100, 600):
        registry.record_request(status, 0.0)
    assert len(registry.snapshot()["requests"]["by_status"]) == 500


@pytest.mark.parametrize("status", [99, 600, True, "200", None])
def test_registry_rejects_invalid_status(status):
    with pytest.raises(ValueError):
        MetricsRegistry().record_request(status, 1.0)


@pytest.mark.parametrize(
    "duration", [-1.0, float("inf"), float("nan"), True, "1"]
)
def test_registry_rejects_invalid_duration(duration):
    with pytest.raises(ValueError):
        MetricsRegistry().record_request(200, duration)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"outcome": "done"},
        {"outcome": "succeeded", "model_calls": -1},
        {"outcome": "succeeded", "tool_calls": True},
    ],
)
def test_registry_rejects_invalid_agent_run(kwargs):
    with pytest.raises(ValueError):
        MetricsRegistry().record_agent_run(**kwargs)


def test_registry_rejects_invalid_approval_event():
    with pytest.raises(ValueError):
        MetricsRegistry().record_approval("expired")


def test_registry_concurrent_updates_are_exact():
    registry = MetricsRegistry()

    def record_many():
        for _ in range(1_000):
            registry.record_request(200, 1.0)
            registry.record_agent_run(
                "succeeded", model_calls=1, tool_calls=1
            )

    threads = [threading.Thread(target=record_many) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    snapshot = registry.snapshot()
    assert snapshot["requests"]["total"] == 8_000
    assert snapshot["agent_runs"]["succeeded"] == 8_000
    assert snapshot["model_calls"]["total"] == 8_000
    assert snapshot["tool_calls"]["total"] == 8_000


# --- Middleware unit behavior -----------------------------------------


def call_middleware(middleware, scope):
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b""}

    asyncio.run(middleware(scope, receive, send))
    return sent


def test_middleware_counts_response_and_skips_non_http():
    registry = MetricsRegistry()

    async def inner(scope, receive, send):
        if scope["type"] == "http":
            await send(
                {
                    "type": "http.response.start",
                    "status": 201,
                    "headers": [],
                }
            )
            await send({"type": "http.response.body", "body": b"ok"})

    middleware = MetricsMiddleware(inner, registry=registry)
    call_middleware(middleware, {"type": "http", "path": "/x"})
    call_middleware(middleware, {"type": "lifespan"})

    snapshot = registry.snapshot()
    assert snapshot["requests"]["total"] == 1
    assert snapshot["requests"]["by_status"] == {"201": 1}
    assert snapshot["requests"]["average_latency_ms"] >= 0


def test_middleware_does_not_count_response_that_never_started():
    registry = MetricsRegistry()

    async def inner(scope, receive, send):
        # Disconnect while the body is read: no response at all.
        return None

    middleware = MetricsMiddleware(inner, registry=registry)
    call_middleware(middleware, {"type": "http", "path": "/x"})
    assert registry.snapshot()["requests"]["total"] == 0


def test_middleware_counts_status_even_if_stream_fails():
    registry = MetricsRegistry()

    async def inner(scope, receive, send):
        await send(
            {"type": "http.response.start", "status": 200, "headers": []}
        )
        raise RuntimeError("stream broke")

    middleware = MetricsMiddleware(inner, registry=registry)
    with pytest.raises(RuntimeError):
        call_middleware(middleware, {"type": "http", "path": "/x"})
    assert registry.snapshot()["requests"]["by_status"] == {"200": 1}


# --- Endpoint behavior --------------------------------------------------


def test_metrics_starts_at_zero_and_counts_requests(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        assert client.get("/metrics").json() == ZERO
        assert client.get("/health").status_code == 200
        assert client.get("/no-such-path").status_code == 404
        # The first /metrics call is counted after its snapshot,
        # so this snapshot sees it plus health and the 404, but
        # not itself.
        snapshot = client.get("/metrics").json()
        assert snapshot["requests"]["total"] == 3
        assert snapshot["requests"]["by_status"] == {
            "200": 2,
            "404": 1,
        }
        assert snapshot["requests"]["average_latency_ms"] >= 0
        # And the previous snapshot request appears in the next.
        assert client.get("/metrics").json()["requests"]["total"] == 4


def test_metrics_counts_agent_success_and_approval_flow(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        run = client.post("/agent", json={"text": "calc 2+3"})
        assert run.status_code == 200
        parked = client.post(
            "/agent", json={"text": "delete record-42"}
        )
        assert parked.json()["status"] == "approval_required"
        approval_id = parked.json()["approval_id"]

        snapshot = client.get("/metrics").json()
        assert snapshot["agent_runs"] == {
            "total": 2,
            "succeeded": 1,
            "failed": 0,
            "awaiting_approval": 1,
        }
        # calc: 2 model calls + 1 tool step; delete: 1 + 1.
        assert snapshot["model_calls"]["total"] == 3
        assert snapshot["tool_calls"]["total"] == 2
        assert snapshot["approvals"] == {
            "created": 1,
            "approved": 0,
            "rejected": 0,
        }

        assert (
            client.post(f"/approvals/{approval_id}/approve").status_code
            == 200
        )
        # Idempotent repeat must not double-count the decision.
        assert (
            client.post(f"/approvals/{approval_id}/approve").status_code
            == 200
        )
        snapshot = client.get("/metrics").json()
        assert snapshot["approvals"]["approved"] == 1
        assert snapshot["agent_runs"]["total"] == 2


def test_metrics_counts_rejection_once(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        parked = client.post(
            "/agent", json={"text": "delete record-7"}
        )
        approval_id = parked.json()["approval_id"]
        assert (
            client.post(f"/approvals/{approval_id}/reject").status_code
            == 200
        )
        assert (
            client.post(f"/approvals/{approval_id}/reject").status_code
            == 200
        )
        snapshot = client.get("/metrics").json()
        assert snapshot["approvals"] == {
            "created": 1,
            "approved": 0,
            "rejected": 1,
        }
        assert snapshot["agent_runs"]["awaiting_approval"] == 1


def test_metrics_counts_failed_runs_sync_and_stream(tmp_path):
    with TestClient(
        make_app(tmp_path, model=FailingModel()),
        raise_server_exceptions=False,
    ) as client:
        assert (
            client.post("/agent", json={"text": "hello"}).status_code
            == 503
        )
        streamed = client.post(
            "/agent/stream", json={"text": "hello"}
        )
        assert streamed.status_code == 200
        assert "MODEL_PROVIDER_UNAVAILABLE" in streamed.text
        snapshot = client.get("/metrics").json()
        assert snapshot["agent_runs"] == {
            "total": 2,
            "succeeded": 0,
            "failed": 2,
            "awaiting_approval": 0,
        }
        assert snapshot["requests"]["by_status"] == {
            "200": 1,
            "503": 1,
        }


def test_metrics_counts_tool_failure_run_as_failed(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post("/agent", json={"text": "calc 1/0"})
        assert response.status_code == 422
        snapshot = client.get("/metrics").json()
        assert snapshot["agent_runs"]["failed"] == 1
        assert snapshot["agent_runs"]["succeeded"] == 0
        assert snapshot["model_calls"]["total"] == 2
        assert snapshot["tool_calls"]["total"] == 1


def test_metrics_counts_streaming_success_and_approval(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        streamed = client.post(
            "/agent/stream", json={"text": "calc 2+3"}
        )
        assert streamed.status_code == 200
        parked = client.post(
            "/agent/stream", json={"text": "delete record-9"}
        )
        assert parked.status_code == 200
        assert "approval_required" in parked.text
        snapshot = client.get("/metrics").json()
        assert snapshot["agent_runs"] == {
            "total": 2,
            "succeeded": 1,
            "failed": 0,
            "awaiting_approval": 1,
        }
        assert snapshot["model_calls"]["total"] == 3
        assert snapshot["tool_calls"]["total"] == 2
        assert snapshot["approvals"]["created"] == 1


def test_metrics_requires_token_when_auth_enabled(tmp_path):
    app = make_app(tmp_path, api_token=TOKEN)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        rejected = client.get("/metrics")
        assert rejected.status_code == 401
        assert TOKEN not in rejected.text
        snapshot = client.get("/metrics", headers=AUTH).json()
        # Health and the 401 rejection are both counted.
        assert snapshot["requests"]["by_status"] == {
            "200": 1,
            "401": 1,
        }


def test_metrics_is_rate_limited_like_other_routes(tmp_path):
    app = make_app(tmp_path, limit=2)
    with TestClient(app) as client:
        assert client.get("/metrics").status_code == 200
        assert client.get("/metrics").status_code == 200
        assert client.get("/metrics").status_code == 429
        # Health stays exempt even with the quota exhausted.
        assert client.get("/health").status_code == 200
    snapshot = app.state.metrics.snapshot()
    assert snapshot["requests"]["by_status"] == {
        "200": 3,
        "429": 1,
    }


def test_metrics_never_leaks_parameters_token_or_client(tmp_path):
    app = make_app(tmp_path, api_token=TOKEN)
    with TestClient(app) as client:
        parked = client.post(
            "/agent",
            json={"text": "delete record-secret-xyz"},
            headers=AUTH,
        )
        assert parked.status_code == 200
        response = client.get("/metrics", headers=AUTH)
        assert response.status_code == 200
        assert "record-secret-xyz" not in response.text
        assert "delete_record" not in response.text
        assert TOKEN not in response.text
        assert "testclient" not in response.text
        # The snapshot is exactly the documented aggregate shape.
        assert set(response.json()) == {
            "requests",
            "agent_runs",
            "model_calls",
            "tool_calls",
            "approvals",
        }
        json.dumps(response.json())


def test_metrics_are_per_process_and_reset_for_a_new_app(tmp_path):
    first = make_app(tmp_path)
    with TestClient(first) as client:
        client.post("/agent", json={"text": "calc 2+3"})
        assert client.get("/metrics").json()["agent_runs"]["total"] == 1
    # A new process (new app) starts from zero; nothing is
    # persisted or shared between instances.
    second = make_app(tmp_path)
    with TestClient(second) as client:
        assert client.get("/metrics").json() == ZERO


def _install_trigger(tmp_path, statement):
    import sqlite3

    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(statement)
    finally:
        connection.close()


def test_metrics_completion_persistence_failure_counts_failed(
    tmp_path,
):
    # Regression: the run was counted succeeded before the
    # completion transaction, so a 503 PERSISTENCE_ERROR with the
    # task still running reported succeeded=1, failed=0.
    application = make_app(tmp_path)
    with TestClient(
        application, raise_server_exceptions=False
    ) as client:
        _install_trigger(
            tmp_path,
            "CREATE TRIGGER fail_assistant_insert "
            "BEFORE INSERT ON messages "
            "WHEN NEW.role = 'assistant' "
            "BEGIN SELECT RAISE(ABORT, 'boom'); END",
        )
        response = client.post(
            "/agent", json={"text": "calc 2+3"}
        )
        assert response.status_code == 503
        assert (
            response.json()["error"]["code"]
            == "PERSISTENCE_ERROR"
        )
        snapshot = client.get("/metrics").json()

    assert snapshot["agent_runs"] == {
        "total": 1,
        "succeeded": 0,
        "failed": 1,
        "awaiting_approval": 0,
    }
    # The model/tool work still counts; only the outcome is
    # reclassified.
    assert snapshot["model_calls"]["total"] == 2
    assert snapshot["tool_calls"]["total"] == 1


def test_metrics_parking_persistence_failure_counts_failed(
    tmp_path,
):
    # Regression: a failed approval parking counted
    # awaiting_approval=1 while approvals.created stayed 0 and
    # no approval existed.
    application = make_app(tmp_path)
    with TestClient(
        application, raise_server_exceptions=False
    ) as client:
        _install_trigger(
            tmp_path,
            "CREATE TRIGGER fail_approval_insert "
            "BEFORE INSERT ON tool_approvals "
            "BEGIN SELECT RAISE(ABORT, 'boom'); END",
        )
        response = client.post(
            "/agent", json={"text": "delete record-42"}
        )
        assert response.status_code == 503
        snapshot = client.get("/metrics").json()

    assert snapshot["agent_runs"] == {
        "total": 1,
        "succeeded": 0,
        "failed": 1,
        "awaiting_approval": 0,
    }
    assert snapshot["approvals"] == {
        "created": 0,
        "approved": 0,
        "rejected": 0,
    }


def test_metrics_stream_completion_failure_counts_failed(
    tmp_path,
):
    # The streaming done path had the same ordering: counted
    # succeeded before complete_task_with_message, and the
    # persistence-error handler could not correct it.
    application = make_app(tmp_path)
    with TestClient(
        application, raise_server_exceptions=False
    ) as client:
        _install_trigger(
            tmp_path,
            "CREATE TRIGGER fail_assistant_insert "
            "BEFORE INSERT ON messages "
            "WHEN NEW.role = 'assistant' "
            "BEGIN SELECT RAISE(ABORT, 'boom'); END",
        )
        streamed = client.post(
            "/agent/stream", json={"text": "calc 2+3"}
        )
        assert streamed.status_code == 200
        assert "PERSISTENCE_ERROR" in streamed.text
        snapshot = client.get("/metrics").json()

    assert snapshot["agent_runs"] == {
        "total": 1,
        "succeeded": 0,
        "failed": 1,
        "awaiting_approval": 0,
    }
    assert snapshot["model_calls"]["total"] == 2
    assert snapshot["tool_calls"]["total"] == 1
