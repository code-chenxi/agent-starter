"""Task list endpoint with status filter and summaries.

``GET /tasks`` is the operator view across conversations:
newest first, an optional exact ``status`` filter,
``limit``/``offset`` pagination with total/truncated markers,
and summaries that carry ``usage``/``model_calls``/
``error_code`` and lifecycle timestamps but never ``steps``
(raw tool arguments/results), input/output full text, or
``error_message``.  Due pending approvals are lazily expired
before filtering, so the list never reports a task whose
approval TTL lapsed as still awaiting approval.
"""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.persistence import (
    MAX_PAGINATION_OFFSET,
    PersistenceError,
    SQLiteRepository,
)

INPUT_SECRET = "task-list-input-secret"
OUTPUT_SECRET = "task-list-output-secret"
ARGUMENT_SECRET = "task-list-argument-secret"
RESULT_SECRET = "task-list-result-secret"
ERROR_MESSAGE_SECRET = "task-list-error-secret"
USAGE_SECRET = "task-list-usage-secret"


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def update_row(tmp_path, table, row_id, **columns):
    assignments = ", ".join(f"{name} = ?" for name in columns)
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                f"UPDATE {table} SET {assignments} WHERE id = ?",
                (*columns.values(), row_id),
            )
    finally:
        connection.close()


def seed_task(
    repository,
    tmp_path,
    *,
    status="completed",
    created_at="2026-01-01T00:00:00+00:00",
    error_code=None,
    usage=None,
    model_calls=2,
):
    conversation = repository.create_conversation("List me")
    task = repository.create_task(
        conversation.id, INPUT_SECRET, f"req-{created_at}-{status}"
    )
    update_row(
        tmp_path,
        "agent_tasks",
        task.id,
        status=status,
        created_at=created_at,
        updated_at=created_at,
        started_at=created_at,
        finished_at=(
            created_at
            if status in {"completed", "failed"}
            else None
        ),
        output_text=OUTPUT_SECRET,
        error_code=error_code,
        error_message=ERROR_MESSAGE_SECRET,
        steps_json=json.dumps(
            [
                {
                    "step": 1,
                    "tool": "note_writer",
                    "arguments": {"text": ARGUMENT_SECRET},
                    "result": RESULT_SECRET,
                }
            ]
        ),
        usage_json=json.dumps(
            usage
            if usage is not None
            else {"prompt_tokens": 11, "completion_tokens": 7}
        ),
        model_calls=model_calls,
    )
    return conversation, task


def test_empty_task_list_shape(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/tasks")
        filtered = client.get(
            "/tasks", params={"status": "failed"}
        )

    assert response.status_code == 200
    assert response.json() == {
        "tasks": [],
        "tasks_total": 0,
        "tasks_truncated": False,
    }
    assert filtered.json() == response.json()


def test_list_is_newest_first_with_redacted_summaries(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, older = seed_task(
            repository,
            tmp_path,
            status="failed",
            created_at="2026-01-01T00:00:00+00:00",
            error_code="TOOL_FAILED",
            usage={"prompt_tokens": 3},
            model_calls=1,
        )
        conversation, newer = seed_task(
            repository,
            tmp_path,
            status="completed",
            created_at="2026-01-02T00:00:00+00:00",
        )
        response = client.get("/tasks")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tasks_total"] == 2
    assert payload["tasks_truncated"] is False
    assert [item["id"] for item in payload["tasks"]] == [
        newer.id,
        older.id,
    ]
    summary = payload["tasks"][0]
    assert summary["conversation_id"] == conversation.id
    assert summary["request_id"] == newer.request_id
    assert summary["status"] == "completed"
    assert summary["error_code"] is None
    assert summary["usage"] == {
        "prompt_tokens": 11,
        "completion_tokens": 7,
    }
    assert summary["model_calls"] == 2
    assert summary["created_at"].startswith("2026-01-02")
    assert summary["updated_at"].startswith("2026-01-02")
    assert summary["started_at"].startswith("2026-01-02")
    assert summary["finished_at"].startswith("2026-01-02")
    failed = payload["tasks"][1]
    assert failed["error_code"] == "TOOL_FAILED"
    assert failed["usage"] == {"prompt_tokens": 3}
    assert failed["model_calls"] == 1
    # Steps, full input/output text, and the error message
    # never appear, as keys or as values.
    for item in payload["tasks"]:
        for field in (
            "steps",
            "input_text",
            "output_text",
            "error_message",
        ):
            assert field not in item
    for secret in (
        INPUT_SECRET,
        OUTPUT_SECRET,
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
            seed_task(
                repository,
                tmp_path,
                created_at="2026-01-01T00:00:00+00:00",
            )[1]
            for _ in range(3)
        ]
        payload = client.get("/tasks").json()

    assert [item["id"] for item in payload["tasks"]] == [
        task.id for task in reversed(seeded)
    ]


@pytest.mark.parametrize(
    "status",
    [
        "pending",
        "running",
        "awaiting_approval",
        "completed",
        "failed",
    ],
)
def test_status_filter_returns_only_matching(tmp_path, status):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        seeded = {}
        for index, candidate in enumerate(
            [
                "pending",
                "running",
                "awaiting_approval",
                "completed",
                "failed",
            ]
        ):
            seeded[candidate] = seed_task(
                repository,
                tmp_path,
                status=candidate,
                created_at=f"2026-01-0{index + 1}T00:00:00+00:00",
                error_code=(
                    "TOOL_FAILED" if candidate == "failed" else None
                ),
            )[1]
        response = client.get(
            "/tasks", params={"status": status}
        )
        unfiltered = client.get("/tasks")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tasks_total"] == 1
    assert [item["id"] for item in payload["tasks"]] == [
        seeded[status].id
    ]
    assert payload["tasks"][0]["status"] == status
    assert unfiltered.json()["tasks_total"] == 5


@pytest.mark.parametrize(
    "params",
    [
        {"status": "unknown"},
        {"status": "COMPLETED"},
        {"status": ""},
        {"status": "pending,failed"},
        {"limit": 0},
        {"limit": 201},
        {"limit": "many"},
        {"offset": -1},
        {"offset": MAX_PAGINATION_OFFSET + 1},
    ],
)
def test_invalid_list_parameters_are_422(tmp_path, params):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/tasks", params=params)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_pagination_pages_total_and_truncated(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        seeded = [
            seed_task(
                repository,
                tmp_path,
                created_at=f"2026-01-0{index + 1}T00:00:00+00:00",
            )[1]
            for index in range(5)
        ]
        newest_first = [task.id for task in reversed(seeded)]
        first = client.get(
            "/tasks", params={"limit": 2, "offset": 0}
        ).json()
        second = client.get(
            "/tasks", params={"limit": 2, "offset": 2}
        ).json()
        third = client.get(
            "/tasks", params={"limit": 2, "offset": 4}
        ).json()
        beyond = client.get(
            "/tasks", params={"limit": 2, "offset": 5}
        ).json()

    assert [item["id"] for item in first["tasks"]] == (
        newest_first[:2]
    )
    assert [item["id"] for item in second["tasks"]] == (
        newest_first[2:4]
    )
    assert [item["id"] for item in third["tasks"]] == (
        newest_first[4:]
    )
    for page in (first, second, third, beyond):
        assert page["tasks_total"] == 5
    assert first["tasks_truncated"] is True
    assert second["tasks_truncated"] is True
    assert third["tasks_truncated"] is False
    # An offset past the end is an empty page, not an error, and
    # the total still describes the filtered set.
    assert beyond["tasks"] == []
    assert beyond["tasks_truncated"] is False


def seed_awaiting_task(repository, tmp_path, *, expires_at):
    conversation = repository.create_conversation("Awaiting")
    task = repository.create_task(
        conversation.id, INPUT_SECRET, f"req-{expires_at}"
    )
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id=f"call-{expires_at}",
        tool_name="note_writer",
        arguments={"text": ARGUMENT_SECRET},
        steps=[
            {
                "step": 1,
                "tool": "note_writer",
                "arguments": {"text": ARGUMENT_SECRET},
                "result": RESULT_SECRET,
            }
        ],
        usage={"prompt_tokens": 5},
        model_calls=1,
    )
    update_row(
        tmp_path,
        "tool_approvals",
        approval.id,
        expires_at=expires_at,
    )
    return conversation, task, approval


def test_due_approval_expires_before_filtering(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, due_task, _ = seed_awaiting_task(
            repository,
            tmp_path,
            expires_at="2020-01-02T00:00:00+00:00",
        )
        _, fresh_task, _ = seed_awaiting_task(
            repository,
            tmp_path,
            expires_at="2999-01-02T00:00:00+00:00",
        )
        # The list is the first read after the TTL lapsed: no
        # detail/task read has triggered the scoped sweep.
        awaiting = client.get(
            "/tasks", params={"status": "awaiting_approval"}
        ).json()
        failed = client.get(
            "/tasks", params={"status": "failed"}
        ).json()
        unfiltered = client.get("/tasks")

    assert [item["id"] for item in awaiting["tasks"]] == [
        fresh_task.id
    ]
    assert awaiting["tasks_total"] == 1
    assert [item["id"] for item in failed["tasks"]] == [
        due_task.id
    ]
    expired = failed["tasks"][0]
    assert expired["status"] == "failed"
    assert expired["error_code"] == "TOOL_APPROVAL_EXPIRED"
    assert expired["usage"] == {"prompt_tokens": 5}
    assert expired["model_calls"] == 1
    assert expired["finished_at"] is not None
    assert unfiltered.json()["tasks_total"] == 2
    assert {
        item["id"]: item["status"]
        for item in unfiltered.json()["tasks"]
    } == {due_task.id: "failed", fresh_task.id: "awaiting_approval"}
    for secret in (ARGUMENT_SECRET, RESULT_SECRET, INPUT_SECRET):
        assert secret not in unfiltered.text


def test_corrupt_unread_columns_do_not_block_list(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, task = seed_task(repository, tmp_path)
        update_row(
            tmp_path, "agent_tasks", task.id, steps_json="{not json"
        )
        listing = client.get("/tasks")
        detail = client.get(f"/tasks/{task.id}")

    # The summary query never reads steps/input/output/error
    # columns, so their corruption cannot block the list...
    assert listing.status_code == 200
    assert listing.json()["tasks_total"] == 1
    assert ARGUMENT_SECRET not in listing.text
    # ...while the detail read still fails closed on it.
    assert detail.status_code == 503
    assert detail.json()["error"]["code"] == "PERSISTENCE_ERROR"


def test_corrupt_usage_fails_closed_without_echo(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        _, task = seed_task(repository, tmp_path)
        update_row(
            tmp_path,
            "agent_tasks",
            task.id,
            usage_json=json.dumps({"prompt_tokens": USAGE_SECRET}),
        )
        listing = client.get("/tasks")

    # Usage is a read column, so its corruption is the same
    # fail-closed class as the detail read, with no echo.
    assert listing.status_code == 503
    assert listing.json()["error"]["code"] == "PERSISTENCE_ERROR"
    assert USAGE_SECRET not in listing.text


def test_list_requires_token_when_auth_configured(tmp_path):
    application = make_app(
        tmp_path, api_token="task-list-token-0123456789"
    )
    repository = application.state.repository
    with TestClient(application) as client:
        seed_task(repository, tmp_path)
        unauthenticated = client.get("/tasks")
        authenticated = client.get(
            "/tasks",
            headers={
                "Authorization": (
                    "Bearer task-list-token-0123456789"
                )
            },
        )

    assert unauthenticated.status_code == 401
    assert INPUT_SECRET not in unauthenticated.text
    assert authenticated.status_code == 200
    assert authenticated.json()["tasks_total"] == 1
    assert "task-list-token" not in authenticated.text


def test_list_is_rate_limited(tmp_path):
    application = make_app(tmp_path, rate_limit_per_minute=1)
    with TestClient(application) as client:
        first = client.get("/tasks")
        second = client.get("/tasks")
        health = client.get("/health")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert health.status_code == 200


def test_repository_list_validates_and_clamps(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    _, task = seed_task(repository, tmp_path)

    page, total = repository.list_task_summaries(
        status="completed", limit=0, offset=-5
    )
    assert [item.id for item in page] == [task.id]
    assert total == 1
    assert page[0].usage == {
        "prompt_tokens": 11,
        "completion_tokens": 7,
    }
    for field in (
        "steps",
        "input_text",
        "output_text",
        "error_message",
    ):
        assert not hasattr(page[0], field)

    page, total = repository.list_task_summaries(status="failed")
    assert page == []
    assert total == 0

    with pytest.raises(ValueError) as excinfo:
        repository.list_task_summaries(
            status="bogus-secret-status"  # type: ignore[arg-type]
        )
    assert "bogus-secret-status" not in str(excinfo.value)

    update_row(
        tmp_path,
        "agent_tasks",
        task.id,
        usage_json="{not json",
    )
    with pytest.raises(PersistenceError):
        repository.list_task_summaries()
