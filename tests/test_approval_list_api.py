"""Approval list endpoint with status filter and summaries.

``GET /approvals`` is the operator/audit view across
conversations: newest first, an optional exact ``status`` filter,
``limit``/``offset`` pagination with total/truncated markers, and
summaries that carry the ``decided_by`` audit fingerprint but
never raw tool ``arguments``, the tool ``result``, or
``error_message``.  Due pending approvals are lazily expired
before filtering, so the list never reports a lapsed TTL as
still pending.
"""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.persistence import MAX_PAGINATION_OFFSET, SQLiteRepository

ARGUMENT_SECRET = "approval-list-argument-secret"
RESULT_SECRET = "approval-list-result-secret"
ERROR_MESSAGE_SECRET = "approval-list-error-secret"
DECIDED_BY = "api-token:0123456789abcdef"


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def update_approval(tmp_path, approval_id, **columns):
    assignments = ", ".join(f"{name} = ?" for name in columns)
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                f"UPDATE tool_approvals SET {assignments} "
                "WHERE id = ?",
                (*columns.values(), approval_id),
            )
    finally:
        connection.close()


def seed_approval(
    repository,
    tmp_path,
    *,
    status="pending",
    created_at="2026-01-01T00:00:00+00:00",
    tool_name="note_writer",
    decided_by=None,
    error_code=None,
    expires_at="2999-01-01T00:00:00+00:00",
):
    conversation = repository.create_conversation("List me")
    task = repository.create_task(
        conversation.id, "write the note", f"req-{created_at}"
    )
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id=f"call-{created_at}-{status}",
        tool_name=tool_name,
        arguments={"text": ARGUMENT_SECRET},
        steps=[],
        usage={},
        model_calls=1,
    )
    update_approval(
        tmp_path,
        approval.id,
        status=status,
        created_at=created_at,
        updated_at=created_at,
        expires_at=expires_at,
        decided_by=decided_by,
        decided_at=(
            created_at if decided_by is not None else None
        ),
        error_code=error_code,
        result=RESULT_SECRET,
        error_message=ERROR_MESSAGE_SECRET,
    )
    return conversation, task, approval


def test_empty_approval_list_shape(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/approvals")
        filtered = client.get(
            "/approvals", params={"status": "pending"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "approvals": [],
        "approvals_total": 0,
        "approvals_truncated": False,
    }
    assert filtered.json() == response.json()


def test_list_is_newest_first_with_redacted_summaries(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, _, older = seed_approval(
            repository,
            tmp_path,
            status="approved",
            created_at="2026-01-01T00:00:00+00:00",
            decided_by=DECIDED_BY,
        )
        conversation, task, newer = seed_approval(
            repository,
            tmp_path,
            status="pending",
            created_at="2026-01-02T00:00:00+00:00",
        )
        response = client.get("/approvals")

    assert response.status_code == 200
    payload = response.json()
    assert payload["approvals_total"] == 2
    assert payload["approvals_truncated"] is False
    assert [item["id"] for item in payload["approvals"]] == [
        newer.id,
        older.id,
    ]
    summary = payload["approvals"][0]
    assert summary["task_id"] == task.id
    assert summary["conversation_id"] == conversation.id
    assert summary["tool_call_id"] == newer.tool_call_id
    assert summary["tool_name"] == "note_writer"
    assert summary["status"] == "pending"
    assert summary["error_code"] is None
    assert summary["decided_at"] is None
    assert summary["decided_by"] is None
    assert summary["expires_at"].startswith("2999-01-01")
    # The audit fingerprint is part of the list view...
    assert payload["approvals"][1]["decided_by"] == DECIDED_BY
    assert payload["approvals"][1]["decided_at"] is not None
    # ...but arguments, result, and error message never appear,
    # as keys or as values.
    for item in payload["approvals"]:
        for field in ("arguments", "result", "error_message"):
            assert field not in item
    for secret in (
        ARGUMENT_SECRET,
        RESULT_SECRET,
        ERROR_MESSAGE_SECRET,
    ):
        assert secret not in response.text


def test_list_same_timestamp_breaks_ties_by_insertion(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        seeded = [
            seed_approval(
                repository,
                tmp_path,
                created_at="2026-01-01T00:00:00+00:00",
                tool_name=f"tool_{index}",
            )[2]
            for index in range(3)
        ]
        payload = client.get("/approvals").json()

    assert [item["id"] for item in payload["approvals"]] == [
        approval.id for approval in reversed(seeded)
    ]


@pytest.mark.parametrize(
    "status",
    ["pending", "executing", "approved", "rejected", "failed"],
)
def test_status_filter_returns_only_matching(tmp_path, status):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        seeded = {}
        for index, candidate in enumerate(
            [
                "pending",
                "executing",
                "approved",
                "rejected",
                "failed",
            ]
        ):
            seeded[candidate] = seed_approval(
                repository,
                tmp_path,
                status=candidate,
                created_at=f"2026-01-0{index + 1}T00:00:00+00:00",
                decided_by=(
                    "anonymous"
                    if candidate in {"approved", "rejected"}
                    else None
                ),
                error_code=(
                    "TOOL_FAILED" if candidate == "failed" else None
                ),
            )[2]
        response = client.get(
            "/approvals", params={"status": status}
        )
        unfiltered = client.get("/approvals")

    assert response.status_code == 200
    payload = response.json()
    assert payload["approvals_total"] == 1
    assert [item["id"] for item in payload["approvals"]] == [
        seeded[status].id
    ]
    assert payload["approvals"][0]["status"] == status
    assert unfiltered.json()["approvals_total"] == 5


@pytest.mark.parametrize(
    "params",
    [
        {"status": "unknown"},
        {"status": "PENDING"},
        {"status": ""},
        {"status": "pending,approved"},
        {"limit": 0},
        {"limit": 201},
        {"limit": "many"},
        {"offset": -1},
        {"offset": MAX_PAGINATION_OFFSET + 1},
    ],
)
def test_invalid_list_parameters_are_422(tmp_path, params):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/approvals", params=params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_pagination_pages_total_and_truncated(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        seeded = [
            seed_approval(
                repository,
                tmp_path,
                created_at=f"2026-01-0{index + 1}T00:00:00+00:00",
            )[2]
            for index in range(5)
        ]
        newest_first = [
            approval.id for approval in reversed(seeded)
        ]
        first = client.get(
            "/approvals", params={"limit": 2, "offset": 0}
        ).json()
        second = client.get(
            "/approvals", params={"limit": 2, "offset": 2}
        ).json()
        third = client.get(
            "/approvals", params={"limit": 2, "offset": 4}
        ).json()
        beyond = client.get(
            "/approvals", params={"limit": 2, "offset": 5}
        ).json()

    assert [item["id"] for item in first["approvals"]] == (
        newest_first[:2]
    )
    assert [item["id"] for item in second["approvals"]] == (
        newest_first[2:4]
    )
    assert [item["id"] for item in third["approvals"]] == (
        newest_first[4:]
    )
    for page in (first, second, third, beyond):
        assert page["approvals_total"] == 5
    assert first["approvals_truncated"] is True
    assert second["approvals_truncated"] is True
    assert third["approvals_truncated"] is False
    # An offset past the end is an empty page, not an error, and
    # the total still describes the filtered set.
    assert beyond["approvals"] == []
    assert beyond["approvals_truncated"] is False


def test_due_pending_approval_expires_before_filtering(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, due_task, due = seed_approval(
            repository,
            tmp_path,
            status="pending",
            created_at="2026-01-01T00:00:00+00:00",
            expires_at="2020-01-02T00:00:00+00:00",
        )
        _, _, fresh = seed_approval(
            repository,
            tmp_path,
            status="pending",
            created_at="2026-01-02T00:00:00+00:00",
        )
        # The list is the first read after the TTL lapsed: no
        # detail/task read has triggered the scoped sweep.
        pending = client.get(
            "/approvals", params={"status": "pending"}
        ).json()
        failed = client.get(
            "/approvals", params={"status": "failed"}
        ).json()
        unfiltered = client.get("/approvals").json()

    assert [item["id"] for item in pending["approvals"]] == [
        fresh.id
    ]
    assert pending["approvals_total"] == 1
    assert [item["id"] for item in failed["approvals"]] == [due.id]
    expired = failed["approvals"][0]
    assert expired["status"] == "failed"
    assert expired["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert expired["decided_at"] is not None
    # System-terminalized: no decision principal is invented.
    assert expired["decided_by"] is None
    assert unfiltered["approvals_total"] == 2
    assert {
        item["id"]: item["status"]
        for item in unfiltered["approvals"]
    } == {due.id: "failed", fresh.id: "pending"}
    # The awaiting task terminalized with its approval.
    task = repository.get_task(due_task.id)
    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "TOOL_APPROVAL_EXPIRED"


def test_corrupt_unread_columns_do_not_block_list(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, _, approval = seed_approval(repository, tmp_path)
        update_approval(
            tmp_path, approval.id, arguments_json="{not json"
        )
        listing = client.get("/approvals")
        detail = client.get(f"/approvals/{approval.id}")

    # The summary query never reads arguments/result/error
    # columns, so their corruption cannot block the list...
    assert listing.status_code == 200
    assert listing.json()["approvals_total"] == 1
    assert ARGUMENT_SECRET not in listing.text
    # ...while the detail read still fails closed on it.
    assert detail.status_code == 503
    assert detail.json()["error"]["code"] == "PERSISTENCE_ERROR"


def test_list_requires_token_when_auth_configured(tmp_path):
    application = make_app(
        tmp_path, api_token="list-test-token-0123456789"
    )
    repository = application.state.repository
    with TestClient(application) as client:
        seed_approval(
            repository, tmp_path, decided_by=DECIDED_BY
        )
        unauthenticated = client.get("/approvals")
        authenticated = client.get(
            "/approvals",
            headers={
                "Authorization": (
                    "Bearer list-test-token-0123456789"
                )
            },
        )

    assert unauthenticated.status_code == 401
    assert ARGUMENT_SECRET not in unauthenticated.text
    assert authenticated.status_code == 200
    assert authenticated.json()["approvals_total"] == 1
    # Only the fingerprint is listed, never the token itself.
    assert "list-test-token" not in authenticated.text


def test_list_is_rate_limited(tmp_path):
    application = make_app(tmp_path, rate_limit_per_minute=1)
    with TestClient(application) as client:
        first = client.get("/approvals")
        second = client.get("/approvals")
        health = client.get("/health")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert health.status_code == 200


def test_repository_list_validates_and_clamps(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    _, _, approval = seed_approval(repository, tmp_path)

    page, total = repository.list_approval_summaries(
        status="pending", limit=0, offset=-5
    )
    assert [item.id for item in page] == [approval.id]
    assert total == 1
    assert not hasattr(page[0], "arguments")
    assert not hasattr(page[0], "result")
    assert not hasattr(page[0], "error_message")

    page, total = repository.list_approval_summaries(
        status="approved"
    )
    assert page == []
    assert total == 0

    with pytest.raises(ValueError) as excinfo:
        repository.list_approval_summaries(
            status="bogus-secret-status"  # type: ignore[arg-type]
        )
    assert "bogus-secret-status" not in str(excinfo.value)
