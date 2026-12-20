"""Readiness probe (GET /ready) separate from liveness (/health)."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.base import ModelClient, ModelResponse
from app.models.mock import MockModelClient
from app.persistence import PersistenceError, SQLiteRepository
from app.rag import MAX_KNOWLEDGE_DOCUMENT_BYTES

TOKEN = "ready-probe-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


class RealModel(ModelClient):
    mode = "real"

    def __init__(self):
        self.calls = 0

    async def generate(self, messages, tools=None):
        self.calls += 1
        return ModelResponse(content="ok")


class UnknownModeModel(ModelClient):
    mode = "weird-secret-mode"

    async def generate(self, messages, tools=None):
        return ModelResponse(content="ok")


def make_knowledge(tmp_path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir(exist_ok=True)
    (knowledge / "testing.md").write_text(
        "# Testing\n\nRun pytest to verify the offline suite.",
        encoding="utf-8",
    )
    return knowledge


def make_app(tmp_path, **overrides):
    settings_kwargs = {
        "model_mode": "mock",
        "database_path": str(tmp_path / "agent.db"),
        "knowledge_dir": str(make_knowledge(tmp_path)),
    }
    settings_kwargs.update(overrides.pop("settings", {}))
    return create_app(
        Settings(**settings_kwargs),
        model_client=overrides.pop("model_client", MockModelClient()),
        **overrides,
    )


def block_conversation_inserts(database_path):
    """Make conversation inserts fail like a read-only database.

    A trigger is used instead of file permissions so the failure
    also reproduces when tests run as root.
    """
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TRIGGER block_inserts
            BEFORE INSERT ON conversations
            BEGIN
                SELECT RAISE(ABORT, 'secret-trigger-detail');
            END
            """
        )
        connection.commit()
    finally:
        connection.close()


def unblock_conversation_inserts(database_path):
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("DROP TRIGGER block_inserts")
        connection.commit()
    finally:
        connection.close()


# --- Healthy instance ---------------------------------------------------


def test_ready_reports_all_checks_and_health_is_unchanged(tmp_path):
    client = TestClient(make_app(tmp_path))

    ready = client.get("/ready")
    health = client.get("/health")

    assert ready.status_code == 200
    assert ready.json() == {
        "status": "ready",
        "mode": "mock",
        "checks": {
            "database": "ok",
            "model": "ok",
            "knowledge": "ready",
            "shutdown": "ok",
        },
    }
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["mode"] == "mock"
    # The rolled-back probe insert leaves no conversation behind.
    assert client.get("/conversations").json() == []


def test_empty_knowledge_base_is_still_ready(tmp_path):
    client = TestClient(
        make_app(
            tmp_path,
            settings={"knowledge_dir": str(tmp_path / "missing")},
        )
    )

    ready = client.get("/ready")

    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["checks"]["knowledge"] == "empty"


def test_auto_fallback_to_mock_is_ready(tmp_path):
    client = TestClient(
        make_app(tmp_path, settings={"model_mode": "auto"})
    )

    ready = client.get("/ready")

    assert ready.status_code == 200
    assert ready.json()["mode"] == "mock"
    assert ready.json()["checks"]["model"] == "ok"


def test_real_mode_ready_without_calling_provider_or_leaking_config(
    tmp_path,
):
    model = RealModel()
    client = TestClient(
        make_app(
            tmp_path,
            settings={
                "model_mode": "real",
                "model_api_key": "secret-api-key-value",
                "model_base_url": "https://example.invalid/secret-path",
                "model_name": "secret-model-name",
            },
            model_client=model,
        )
    )

    ready = client.get("/ready")

    assert ready.status_code == 200
    assert ready.json()["mode"] == "real"
    assert ready.json()["checks"]["model"] == "ok"
    # Configuration-only check: the provider is never contacted.
    assert model.calls == 0
    for leaked in (
        "secret-api-key-value",
        "example.invalid",
        "secret-path",
        "secret-model-name",
        str(tmp_path),
    ):
        assert leaked not in ready.text


# --- Failed checks: 503 uniform envelope --------------------------------


def test_unwritable_database_is_not_ready_but_health_stays_ok(tmp_path):
    client = TestClient(make_app(tmp_path))
    assert client.get("/ready").status_code == 200
    block_conversation_inserts(tmp_path / "agent.db")
    try:
        ready = client.get(
            "/ready",
            headers={"X-Request-ID": "ready-probe-1"},
        )
        health = client.get("/health")
    finally:
        unblock_conversation_inserts(tmp_path / "agent.db")

    assert ready.status_code == 503
    body = ready.json()
    assert body["status"] == "not_ready"
    assert body["checks"] == {
        "database": "error",
        "model": "ok",
        "knowledge": "ready",
        "shutdown": "ok",
    }
    assert body["error"] == {
        "code": "NOT_READY",
        "message": "服务尚未就绪",
        "request_id": "ready-probe-1",
    }
    assert ready.headers["x-request-id"] == "ready-probe-1"
    # Internal failure detail and configuration never leak.
    assert "secret-trigger-detail" not in ready.text
    assert str(tmp_path) not in ready.text
    # Liveness is unaffected by the dependency failure.
    assert health.status_code == 200
    # Recovery is picked up and no probe row was ever persisted.
    assert client.get("/ready").status_code == 200
    assert client.get("/conversations").json() == []


def test_explicit_real_mode_serving_mock_is_not_ready(tmp_path):
    # No key: build_model_client falls back to mock even though
    # the operator explicitly asked for real.
    application = create_app(
        Settings(
            model_mode="real",
            database_path=str(tmp_path / "agent.db"),
            knowledge_dir=str(make_knowledge(tmp_path)),
        )
    )
    client = TestClient(application)

    ready = client.get("/ready")
    health = client.get("/health")

    assert ready.status_code == 503
    assert ready.json()["mode"] == "mock"
    assert ready.json()["checks"]["model"] == "error"
    assert ready.json()["error"]["code"] == "NOT_READY"
    assert health.status_code == 200
    assert health.json()["mode"] == "mock"


def test_unknown_client_mode_is_not_ready_and_not_echoed(tmp_path):
    client = TestClient(
        make_app(tmp_path, model_client=UnknownModeModel())
    )

    ready = client.get("/ready")

    assert ready.status_code == 503
    assert ready.json()["checks"]["model"] == "error"
    assert "weird-secret-mode" not in ready.text


def test_unavailable_knowledge_is_not_ready(tmp_path):
    knowledge = make_knowledge(tmp_path)
    (knowledge / "big.md").write_text(
        "x" * (MAX_KNOWLEDGE_DOCUMENT_BYTES + 1),
        encoding="utf-8",
    )
    client = TestClient(make_app(tmp_path))

    ready = client.get("/ready")

    assert ready.status_code == 503
    assert ready.json()["checks"] == {
        "database": "ok",
        "model": "ok",
        "knowledge": "unavailable",
        "shutdown": "ok",
    }
    assert ready.json()["error"]["code"] == "NOT_READY"
    assert str(tmp_path) not in ready.text


def test_knowledge_check_exception_is_not_ready_not_500(tmp_path):
    class ExplodingRag:
        def status(self):
            raise RuntimeError("secret-knowledge-detail")

    client = TestClient(make_app(tmp_path, rag_service=ExplodingRag()))

    ready = client.get("/ready")

    assert ready.status_code == 503
    assert ready.json()["checks"]["knowledge"] == "unavailable"
    assert "secret-knowledge-detail" not in ready.text


def test_database_check_exception_is_not_ready_not_500(tmp_path):
    class ExplodingRepository:
        def check_writable(self):
            raise RuntimeError("secret-database-detail")

    client = TestClient(
        make_app(tmp_path, repository=ExplodingRepository())
    )

    ready = client.get("/ready")

    assert ready.status_code == 503
    assert ready.json()["checks"]["database"] == "error"
    assert "secret-database-detail" not in ready.text


# --- Repository probe -----------------------------------------------------


def test_check_writable_persists_nothing(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    try:
        repository.check_writable()
        repository.check_writable()
        assert repository.list_conversations() == []
        created = repository.create_conversation("kept")
        repository.check_writable()
        listed = repository.list_conversations()
        assert [item.id for item in listed] == [created.id]
    finally:
        repository.close()


def test_check_writable_raises_when_writes_fail(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    try:
        repository.check_writable()
        block_conversation_inserts(database)
        try:
            with pytest.raises(PersistenceError):
                repository.check_writable()
        finally:
            unblock_conversation_inserts(database)
        repository.check_writable()
        assert repository.list_conversations() == []
    finally:
        repository.close()


def test_check_writable_memory_database():
    repository = SQLiteRepository(":memory:")
    try:
        repository.check_writable()
        assert repository.list_conversations() == []
    finally:
        repository.close()


# --- Auth and rate-limit policy -------------------------------------------


def test_ready_requires_token_when_configured_health_stays_open(
    tmp_path,
):
    client = TestClient(
        make_app(tmp_path, settings={"api_token": TOKEN})
    )

    assert client.get("/health").status_code == 200
    missing = client.get("/ready")
    wrong = client.get(
        "/ready",
        headers={"Authorization": "Bearer wrong-token"},
    )
    allowed = client.get("/ready", headers=AUTH)

    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "UNAUTHORIZED"
    assert wrong.status_code == 401
    assert TOKEN not in missing.text
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "ready"


def test_rate_limit_covers_ready_and_exempts_health(tmp_path):
    client = TestClient(
        make_app(
            tmp_path,
            settings={"rate_limit_per_minute": 2},
        )
    )

    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    assert client.get("/ready").status_code == 200
    limited = client.get("/ready")
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    # Liveness probes are never throttled.
    assert client.get("/health").status_code == 200
