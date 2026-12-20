"""Optional API token authentication and approval decision audit."""

import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import sqlite3

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.approvals import ApprovalService
from app.core.auth import (
    ApiTokenAuthMiddleware,
    api_token_principal,
    decision_principal,
)
from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec

TOKEN = "test-token-0123456789abcdef"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
FINGERPRINT = (
    "api-token:"
    + hashlib.sha256(TOKEN.encode("utf-8")).hexdigest()[:12]
)


class DeleteArguments(BaseModel):
    record_id: str


def approval_registry(calls: list[str]) -> ToolRegistry:
    registry = ToolRegistry()

    def delete(record_id: str) -> str:
        calls.append(record_id)
        return json.dumps({"record_id": record_id, "deleted": True})

    registry.register(
        ToolSpec(
            name="delete_record",
            description="Delete a record after approval.",
            arguments_model=DeleteArguments,
            handler=delete,
            requires_approval=True,
        )
    )
    return registry


def make_app(tmp_path, calls, *, api_token=None, database=None):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=database or str(tmp_path / "agent.db"),
            api_token=api_token,
        ),
        model_client=MockModelClient(),
        tool_registry=approval_registry(calls),
    )


def park_approval(client, headers=None) -> str:
    run = client.post(
        "/agent",
        json={"text": "delete record-42"},
        headers=headers or {},
    )
    assert run.status_code == 200
    assert run.json()["status"] == "approval_required"
    return run.json()["approval_id"]


# --- Settings -----------------------------------------------------------


def test_api_token_defaults_to_disabled_and_blank_means_disabled():
    assert Settings.from_env({}).api_token is None
    assert Settings.from_env({"AGENT_API_TOKEN": ""}).api_token is None
    assert Settings.from_env({"AGENT_API_TOKEN": "   "}).api_token is None
    assert Settings(api_token="  ").api_token is None


def test_api_token_from_env_is_stripped_and_hidden_from_repr():
    settings = Settings.from_env({"AGENT_API_TOKEN": f"  {TOKEN}\n"})
    assert settings.api_token == TOKEN
    assert TOKEN not in repr(settings)


@pytest.mark.parametrize(
    "bad",
    ["has space", "tab\ttoken", "new\nline", "tökén", "token\x7f"],
)
def test_api_token_rejects_non_header_safe_values_without_echo(bad):
    with pytest.raises(ValueError) as caught:
        Settings(api_token=bad)
    assert bad not in str(caught.value)


def test_decision_principal_fingerprint_and_anonymous():
    assert decision_principal(None) == "anonymous"
    assert decision_principal(TOKEN) == FINGERPRINT
    assert api_token_principal(TOKEN) == FINGERPRINT
    assert TOKEN not in FINGERPRINT
    # Rotation changes the fingerprint; the same token is stable.
    assert api_token_principal(TOKEN + "x") != FINGERPRINT


# --- No token configured: backward compatible ---------------------------


def test_without_token_everything_is_open_and_decision_is_anonymous(
    tmp_path,
):
    calls: list[str] = []
    application = make_app(tmp_path, calls)
    with TestClient(application) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/conversations").status_code == 200
        assert client.get("/docs").status_code == 200
        approval_id = park_approval(client)
        pending = client.get(f"/approvals/{approval_id}").json()
        assert pending["decided_by"] is None
        assert pending["decided_at"] is None
        approved = client.post(f"/approvals/{approval_id}/approve")
        assert approved.status_code == 200
        decided = client.get(f"/approvals/{approval_id}").json()
    assert calls == ["record-42"]
    assert decided["status"] == "approved"
    assert decided["decided_by"] == "anonymous"
    assert decided["decided_at"] is not None


def test_without_token_reject_records_anonymous(tmp_path):
    calls: list[str] = []
    application = make_app(tmp_path, calls)
    with TestClient(application) as client:
        approval_id = park_approval(client)
        rejected = client.post(f"/approvals/{approval_id}/reject")
    assert rejected.status_code == 200
    approval = rejected.json()["approval"]
    assert approval["status"] == "rejected"
    assert approval["decided_by"] == "anonymous"
    assert approval["decided_at"] is not None
    assert calls == []


# --- Token configured: the gate -----------------------------------------


def test_health_stays_open_and_token_free(tmp_path):
    application = make_app(tmp_path, [], api_token=TOKEN)
    with TestClient(application) as client:
        health = client.get("/health")
    assert health.status_code == 200
    assert TOKEN not in health.text
    assert "api_token" not in health.text


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/conversations"),
        ("POST", "/conversations"),
        ("POST", "/agent"),
        ("POST", "/agent/stream"),
        ("GET", "/knowledge/status"),
        ("GET", "/tasks/some-task"),
        ("GET", "/approvals/some-approval"),
        ("POST", "/approvals/some-approval/approve"),
        ("POST", "/approvals/some-approval/reject"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
        ("GET", "/no-such-route"),
        ("GET", "/health/"),
    ],
)
def test_missing_token_is_uniform_401_everywhere_but_health(
    tmp_path, method, path
):
    application = make_app(tmp_path, [], api_token=TOKEN)
    with TestClient(application) as client:
        response = client.request(method, path, json={})
    assert response.status_code == 401
    error = response.json()["error"]
    assert error["code"] == "UNAUTHORIZED"
    assert error["request_id"]
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.headers["x-request-id"] == error["request_id"]
    assert TOKEN not in response.text


@pytest.mark.parametrize(
    "header",
    [
        "Bearer wrong-token",
        f"Basic {TOKEN}",
        "Bearer",
        f"Bearer {TOKEN} extra",
        TOKEN,
        f"Bearer {TOKEN}x",
    ],
)
def test_wrong_or_malformed_credentials_are_401_without_echo(
    tmp_path, header, caplog
):
    application = make_app(tmp_path, [], api_token=TOKEN)
    with caplog.at_level(logging.WARNING):
        with TestClient(application) as client:
            response = client.get(
                "/conversations",
                headers={"Authorization": header},
            )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert TOKEN not in response.text
    assert "wrong-token" not in response.text
    # Neither credential appears in any log record.
    assert TOKEN not in caplog.text
    assert "wrong-token" not in caplog.text


def test_correct_token_opens_everything_and_scheme_is_case_insensitive(
    tmp_path,
):
    calls: list[str] = []
    application = make_app(tmp_path, calls, api_token=TOKEN)
    with TestClient(application) as client:
        assert client.get("/conversations", headers=AUTH).status_code == 200
        assert client.get("/docs", headers=AUTH).status_code == 200
        lower = client.get(
            "/conversations",
            headers={"Authorization": f"bearer {TOKEN}"},
        )
        assert lower.status_code == 200
        approval_id = park_approval(client, headers=AUTH)
        pending = client.get(
            f"/approvals/{approval_id}", headers=AUTH
        ).json()
    assert pending["status"] == "pending"
    assert pending["decided_by"] is None
    assert pending["decided_at"] is None
    assert TOKEN not in json.dumps(pending)


def test_duplicate_authorization_headers_are_rejected():
    seen = []

    async def inner(scope, receive, send):
        seen.append(scope)

    middleware = ApiTokenAuthMiddleware(inner, api_token=TOKEN)
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b""}

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/conversations",
        "headers": [
            (b"authorization", f"Bearer {TOKEN}".encode()),
            (b"authorization", f"Bearer {TOKEN}".encode()),
        ],
    }
    asyncio.run(middleware(scope, receive, send))
    assert seen == []
    assert sent[0]["status"] == 401


# --- Audit recording under authentication --------------------------------


def test_approve_records_fingerprint_not_plaintext(tmp_path):
    calls: list[str] = []
    database = str(tmp_path / "agent.db")
    application = make_app(
        tmp_path, calls, api_token=TOKEN, database=database
    )
    with TestClient(application) as client:
        approval_id = park_approval(client, headers=AUTH)
        approved = client.post(
            f"/approvals/{approval_id}/approve", headers=AUTH
        )
        assert approved.status_code == 200
        assert TOKEN not in approved.text
        approval = approved.json()["approval"]
        assert approval["decided_by"] == FINGERPRINT
        assert approval["decided_at"] is not None
        # A repeated approve and a late reject keep the original
        # decider instead of overwriting the audit record.
        repeated = client.post(
            f"/approvals/{approval_id}/approve", headers=AUTH
        )
        late_reject = client.post(
            f"/approvals/{approval_id}/reject", headers=AUTH
        )
        decided = client.get(
            f"/approvals/{approval_id}", headers=AUTH
        ).json()
    assert repeated.json()["approval"]["decided_by"] == FINGERPRINT
    assert late_reject.json()["approval"]["decided_by"] == FINGERPRINT
    assert decided["decided_by"] == FINGERPRINT
    assert decided["decided_at"] == approval["decided_at"]
    assert calls == ["record-42"]
    # The plaintext token is nowhere in the database file.
    assert TOKEN.encode() not in (tmp_path / "agent.db").read_bytes()


def test_reject_records_fingerprint_and_decided_at(tmp_path):
    calls: list[str] = []
    application = make_app(tmp_path, calls, api_token=TOKEN)
    with TestClient(application) as client:
        approval_id = park_approval(client, headers=AUTH)
        rejected = client.post(
            f"/approvals/{approval_id}/reject", headers=AUTH
        )
        decided = client.get(
            f"/approvals/{approval_id}", headers=AUTH
        ).json()
    assert rejected.status_code == 200
    assert TOKEN not in rejected.text
    assert decided["status"] == "rejected"
    assert decided["decided_by"] == FINGERPRINT
    assert decided["decided_at"] is not None
    assert calls == []


def test_expired_approval_keeps_decided_by_null(tmp_path):
    calls: list[str] = []
    database = str(tmp_path / "agent.db")
    application = make_app(
        tmp_path, calls, api_token=TOKEN, database=database
    )
    with TestClient(application) as client:
        approval_id = park_approval(client, headers=AUTH)
        # The TTL passes; the approve attempt terminalizes the
        # approval as expired, which is a system outcome, not a
        # decision by the caller.
        connection = sqlite3.connect(database)
        connection.execute(
            "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
            (
                (datetime.now(timezone.utc) - timedelta(hours=1))
                .isoformat(),
                approval_id,
            ),
        )
        connection.commit()
        connection.close()
        attempted = client.post(
            f"/approvals/{approval_id}/approve", headers=AUTH
        )
        decided = client.get(
            f"/approvals/{approval_id}", headers=AUTH
        ).json()
    assert attempted.status_code == 200
    assert decided["status"] == "failed"
    assert decided["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert decided["decided_by"] is None
    assert decided["decided_at"] is not None
    assert calls == []


def test_claim_audit_survives_interrupted_reconciliation(tmp_path):
    # The decider is recorded at claim time, so a crash during
    # execution still leaves an audit trail after reconciliation.
    database = str(tmp_path / "agent.db")
    calls: list[str] = []
    application = make_app(
        tmp_path, calls, api_token=TOKEN, database=database
    )
    with TestClient(application) as client:
        approval_id = park_approval(client, headers=AUTH)
    repository = SQLiteRepository(database)
    claimed, was_claimed = repository.claim_approval(
        approval_id, decided_by=FINGERPRINT
    )
    assert was_claimed
    assert claimed is not None and claimed.decided_by == FINGERPRINT
    repository.reconcile_interrupted_work()
    approval = repository.get_approval(approval_id)
    assert approval is not None
    assert approval.status == "failed"
    assert approval.error_code == "TOOL_APPROVAL_INTERRUPTED"
    assert approval.decided_by == FINGERPRINT
    repository.close()


def test_decided_by_validation_rejects_labels_that_are_not_labels():
    repository = SQLiteRepository(":memory:")
    with pytest.raises(ValueError):
        repository.claim_approval("missing", decided_by="bad\nlabel")
    with pytest.raises(ValueError):
        repository.reject_approval("missing", decided_by="x" * 129)
    repository.close()


# --- Legacy database migration -------------------------------------------


def _legacy_database(path) -> None:
    """Pre-audit schema: tool_approvals has no decided_by column."""
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE conversations (
            id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE agent_tasks (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL,
            request_id TEXT NOT NULL, status TEXT NOT NULL,
            input_text TEXT NOT NULL, output_text TEXT, error_code TEXT,
            error_message TEXT, steps_json TEXT NOT NULL DEFAULT '[]',
            usage_json TEXT NOT NULL DEFAULT '{}',
            model_calls INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            started_at TEXT, finished_at TEXT
        );
        CREATE TABLE tool_approvals (
            id TEXT PRIMARY KEY, task_id TEXT NOT NULL,
            conversation_id TEXT NOT NULL, tool_call_id TEXT NOT NULL,
            tool_name TEXT NOT NULL, arguments_json TEXT NOT NULL,
            status TEXT NOT NULL, result TEXT, error_code TEXT,
            error_message TEXT, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL, expires_at TEXT,
            operation_key TEXT, decided_at TEXT
        );
        """
    )
    stamp = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "INSERT INTO conversations VALUES ('conv-1', 'legacy', ?, ?)",
        (stamp, stamp),
    )
    connection.executemany(
        "INSERT INTO agent_tasks (id, conversation_id, request_id,"
        " status, input_text, created_at, updated_at)"
        " VALUES (?, 'conv-1', ?, ?, 'delete record-9', ?, ?)",
        [
            ("task-done", "request-1", "completed", stamp, stamp),
            ("task-pending", "request-2", "awaiting_approval", stamp, stamp),
        ],
    )
    connection.executemany(
        "INSERT INTO tool_approvals (id, task_id, conversation_id,"
        " tool_call_id, tool_name, arguments_json, status, result,"
        " created_at, updated_at, decided_at)"
        " VALUES (?, ?, 'conv-1', ?, 'delete_record',"
        " '{\"record_id\": \"record-9\"}', ?, ?, ?, ?, ?)",
        [
            (
                "approval-done",
                "task-done",
                "call-1",
                "approved",
                "done",
                stamp,
                stamp,
                stamp,
            ),
            (
                "approval-pending",
                "task-pending",
                "call-2",
                "pending",
                None,
                stamp,
                stamp,
                None,
            ),
        ],
    )
    connection.commit()
    connection.close()


def test_legacy_database_migrates_and_legacy_decider_stays_null(tmp_path):
    database = tmp_path / "legacy.db"
    _legacy_database(database)

    repository = SQLiteRepository(database)
    legacy = repository.get_approval("approval-done")
    assert legacy is not None
    assert legacy.status == "approved"
    # Who decided a pre-migration approval was never recorded and
    # is not fabricated.
    assert legacy.decided_by is None
    assert legacy.decided_at is not None

    columns = {
        row[1]
        for row in sqlite3.connect(database).execute(
            "PRAGMA table_info(tool_approvals)"
        )
    }
    assert "decided_by" in columns

    # New decisions on the migrated database record the audit label.
    service = ApprovalService(repository, approval_registry([]))
    rejected, _task = service.reject(
        "approval-pending", decided_by=FINGERPRINT
    )
    assert rejected.status == "rejected"
    assert rejected.decided_by == FINGERPRINT
    assert rejected.decided_at is not None
    repository.close()
