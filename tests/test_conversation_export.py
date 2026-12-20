"""Conversation export with redacted summaries.

``GET /conversations/{id}/export`` returns a versioned JSON
archive: conversation metadata, full messages, task summaries,
and approval summaries, each collection bounded with
``*_total``/``*_truncated`` markers.  The redaction policy is
the point of the endpoint: raw tool arguments, argument-summary
previews, tool results, error messages, approval
arguments/results, and the ``decided_by`` audit principal never
appear in the payload.
"""

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.persistence import PersistenceError, SQLiteRepository

STEP_SECRET = "step-argument-secret"
RESULT_SECRET = "tool-result-secret"
PREVIEW_SECRET = "preview-secret"
APPROVAL_SECRET = "approval-argument-secret"
APPROVAL_RESULT_SECRET = "approval-result-secret"
DECIDED_BY_SECRET = "api-token:decided-by-secret"
ERROR_MESSAGE_SECRET = "error-message-secret"
ALL_SECRETS = [
    STEP_SECRET,
    RESULT_SECRET,
    PREVIEW_SECRET,
    APPROVAL_SECRET,
    APPROVAL_RESULT_SECRET,
    DECIDED_BY_SECRET,
    ERROR_MESSAGE_SECRET,
]


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def seed_conversation(repository, title="Export me"):
    conversation = repository.create_conversation(title)
    repository.add_message(conversation.id, "user", "hello export")
    repository.add_message(
        conversation.id, "assistant", "hello archive"
    )
    task = repository.create_task(
        conversation.id, "hello export", "req-1"
    )
    repository.complete_task(
        task.id,
        output_text="hello archive",
        steps=[
            {
                "step": 1,
                "tool_call_id": "call-1",
                "tool": "calculator",
                "arguments": {"expression": STEP_SECRET},
                "status": "completed",
                "result": RESULT_SECRET,
                "error_code": None,
                "error_message": ERROR_MESSAGE_SECRET,
                "duration_ms": 12.5,
            },
            {
                "step": 2,
                "tool_call_id": "call-2",
                "tool": "note_writer",
                "arguments": {
                    "__truncated__": True,
                    "original_chars": 9999,
                    "limit_chars": 100,
                    "argument_count": 3,
                    "preview": PREVIEW_SECRET,
                },
                "status": "failed",
                "result": None,
                "error_code": "TOOL_FAILED",
                "error_message": ERROR_MESSAGE_SECRET,
                "duration_ms": 3,
            },
        ],
        usage={"prompt_tokens": 10, "completion_tokens": 5},
        model_calls=2,
    )
    parked = repository.create_task(
        conversation.id, "write the note", "req-2"
    )
    approval = repository.create_approval_for_task(
        parked.id,
        conversation.id,
        tool_call_id="call-3",
        tool_name="note_writer",
        arguments={"text": APPROVAL_SECRET},
        steps=[
            {
                "step": 1,
                "tool_call_id": "call-3",
                "tool": "note_writer",
                "arguments": {"text": APPROVAL_SECRET},
                "status": "pending_approval",
                "result": None,
                "error_code": "APPROVAL_REQUIRED",
                "error_message": ERROR_MESSAGE_SECRET,
                "duration_ms": 1,
            }
        ],
        usage={"prompt_tokens": 4},
        model_calls=1,
    )
    return conversation, task, approval


def plant_approval_secrets(tmp_path, approval_id):
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                "UPDATE tool_approvals SET result = ?, "
                "error_message = ?, decided_by = ? WHERE id = ?",
                (
                    APPROVAL_RESULT_SECRET,
                    ERROR_MESSAGE_SECRET,
                    DECIDED_BY_SECRET,
                    approval_id,
                ),
            )
    finally:
        connection.close()


def test_export_round_trip_with_redacted_summaries(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation, task, approval = seed_conversation(repository)
    plant_approval_secrets(tmp_path, approval.id)

    with TestClient(application) as client:
        response = client.get(
            f"/conversations/{conversation.id}/export"
        )

    assert response.status_code == 200
    assert response.headers["content-disposition"] == (
        f'attachment; filename="conversation-{conversation.id}.json"'
    )
    for secret in ALL_SECRETS:
        assert secret not in response.text
    payload = response.json()
    assert payload["export_version"] == 1
    assert payload["exported_at"]
    assert payload["conversation"]["id"] == conversation.id
    assert payload["conversation"]["title"] == "Export me"
    assert [m["content"] for m in payload["messages"]] == [
        "hello export",
        "hello archive",
    ]
    assert payload["messages_total"] == 2
    assert payload["messages_truncated"] is False
    assert payload["tasks_total"] == 2
    assert payload["tasks_truncated"] is False
    assert payload["approvals_total"] == 1
    assert payload["approvals_truncated"] is False
    assert payload["redaction"] == {
        "tool_arguments_included": False,
        "tool_results_included": False,
        "approval_arguments_included": False,
        "approval_results_included": False,
        "decided_by_included": False,
    }

    completed = next(
        item for item in payload["tasks"] if item["id"] == task.id
    )
    assert completed["status"] == "completed"
    assert completed["input_text"] == "hello export"
    assert completed["output_text"] == "hello archive"
    assert completed["usage"] == {
        "prompt_tokens": 10,
        "completion_tokens": 5,
    }
    assert completed["model_calls"] == 2
    assert "error_message" not in completed
    assert completed["steps_total"] == 2
    assert completed["steps_truncated"] is False
    first, second = completed["steps"]
    assert first == {
        "step": 1,
        "tool_call_id": "call-1",
        "tool": "calculator",
        "status": "completed",
        "duration_ms": 12.5,
        "error_code": None,
        "argument_count": 1,
        "arguments_recorded_truncated": False,
    }
    # The oversized-arguments marker contributes its count only;
    # its preview never leaves the store.
    assert second["argument_count"] == 3
    assert second["arguments_recorded_truncated"] is True
    assert second["error_code"] == "TOOL_FAILED"

    (summary,) = payload["approvals"]
    assert summary["id"] == approval.id
    assert summary["tool_name"] == "note_writer"
    assert summary["status"] == "pending"
    assert summary["conversation_id"] == conversation.id
    for field in ("arguments", "result", "error_message",
                  "decided_by", "tool_call_id"):
        assert field not in summary


def test_export_empty_conversation(tmp_path):
    application = make_app(tmp_path)
    conversation = application.state.repository.create_conversation(
        "Empty"
    )

    with TestClient(application) as client:
        payload = client.get(
            f"/conversations/{conversation.id}/export"
        ).json()

    assert payload["messages"] == []
    assert payload["tasks"] == []
    assert payload["approvals"] == []
    assert payload["messages_total"] == 0
    assert payload["tasks_total"] == 0
    assert payload["approvals_total"] == 0
    assert payload["messages_truncated"] is False
    assert payload["tasks_truncated"] is False
    assert payload["approvals_truncated"] is False


def test_export_pagination_and_truncation_markers(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation, _task, _approval = seed_conversation(repository)
    repository.add_message(conversation.id, "user", "third")

    with TestClient(application) as client:
        first = client.get(
            f"/conversations/{conversation.id}/export",
            params={
                "messages_limit": 2,
                "tasks_limit": 1,
                "approvals_limit": 1,
                "approvals_offset": 1,
            },
        ).json()
        second = client.get(
            f"/conversations/{conversation.id}/export",
            params={"messages_limit": 2, "messages_offset": 2},
        ).json()

    assert [m["content"] for m in first["messages"]] == [
        "hello export",
        "hello archive",
    ]
    assert first["messages_total"] == 3
    assert first["messages_truncated"] is True
    assert len(first["tasks"]) == 1
    assert first["tasks_total"] == 2
    assert first["tasks_truncated"] is True
    assert first["approvals"] == []
    assert first["approvals_total"] == 1
    assert first["approvals_truncated"] is False

    assert [m["content"] for m in second["messages"]] == ["third"]
    assert second["messages_truncated"] is False


def test_export_caps_steps_per_task_with_marker(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation = repository.create_conversation("Many steps")
    task = repository.create_task(conversation.id, "go", "req")
    repository.complete_task(
        task.id,
        output_text="done",
        steps=[
            {
                "step": index + 1,
                "tool_call_id": f"call-{index}",
                "tool": "calculator",
                "arguments": {"expression": STEP_SECRET},
                "status": "completed",
                "result": RESULT_SECRET,
                "duration_ms": 1,
            }
            for index in range(501)
        ],
        usage={},
        model_calls=1,
    )

    with TestClient(application) as client:
        response = client.get(
            f"/conversations/{conversation.id}/export"
        )

    assert STEP_SECRET not in response.text
    assert RESULT_SECRET not in response.text
    (summary,) = response.json()["tasks"]
    assert len(summary["steps"]) == 500
    assert summary["steps_total"] == 501
    assert summary["steps_truncated"] is True


def test_export_malformed_legacy_step_degrades(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation = repository.create_conversation("Legacy")
    task = repository.create_task(conversation.id, "go", "req")
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                "UPDATE agent_tasks SET status = 'completed', "
                "output_text = 'done', steps_json = ? WHERE id = ?",
                (
                    json.dumps(
                        [
                            {
                                "step": "one",
                                "tool": 123,
                                "arguments": [STEP_SECRET],
                                "status": None,
                                "duration_ms": "slow",
                            }
                        ]
                    ),
                    task.id,
                ),
            )
    finally:
        connection.close()

    with TestClient(application) as client:
        response = client.get(
            f"/conversations/{conversation.id}/export"
        )

    assert response.status_code == 200
    assert STEP_SECRET not in response.text
    (step,) = response.json()["tasks"][0]["steps"]
    assert step == {
        "step": 1,
        "tool_call_id": None,
        "tool": None,
        "status": None,
        "duration_ms": None,
        "error_code": None,
        "argument_count": 0,
        "arguments_recorded_truncated": False,
    }


def test_export_isolates_other_conversations(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation, _task, _approval = seed_conversation(repository)
    other = repository.create_conversation("Other")
    repository.add_message(other.id, "user", "other-secret-message")

    with TestClient(application) as client:
        response = client.get(
            f"/conversations/{conversation.id}/export"
        )

    assert "other-secret-message" not in response.text
    assert response.json()["messages_total"] == 2


def test_export_missing_conversation_uniform_404(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/conversations/missing/export")

    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "CONVERSATION_NOT_FOUND"
    assert error["message"]
    assert error["request_id"]


@pytest.mark.parametrize(
    "params",
    [
        {"messages_limit": 0},
        {"messages_limit": 2001},
        {"messages_offset": -1},
        {"messages_offset": 1_000_001},
        {"tasks_limit": 0},
        {"tasks_limit": 2001},
        {"tasks_offset": -1},
        {"approvals_limit": 0},
        {"approvals_limit": 2001},
        {"approvals_offset": -1},
        {"approvals_offset": 1_000_001},
    ],
)
def test_export_rejects_invalid_pagination(tmp_path, params):
    application = make_app(tmp_path)
    conversation = application.state.repository.create_conversation(
        "Paged"
    )

    with TestClient(application) as client:
        response = client.get(
            f"/conversations/{conversation.id}/export",
            params=params,
        )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_export_requires_auth_when_token_configured(tmp_path):
    application = make_app(tmp_path, api_token="export-token")
    conversation, _task, _approval = seed_conversation(
        application.state.repository
    )
    url = f"/conversations/{conversation.id}/export"

    with TestClient(application) as client:
        unauthenticated = client.get(url)
        authenticated = client.get(
            url, headers={"Authorization": "Bearer export-token"}
        )

    assert unauthenticated.status_code == 401
    assert APPROVAL_SECRET not in unauthenticated.text
    assert authenticated.status_code == 200


def test_export_is_rate_limited(tmp_path):
    application = make_app(tmp_path, rate_limit_per_minute=1)
    conversation = application.state.repository.create_conversation(
        "Limited"
    )
    url = f"/conversations/{conversation.id}/export"

    with TestClient(application) as client:
        first = client.get(url)
        second = client.get(url)
        health = client.get("/health")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert health.status_code == 200


def test_repository_approval_summaries_never_read_secrets(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    conversation, _task, approval = seed_conversation(repository)
    plant_approval_secrets(tmp_path, approval.id)
    # Corruption in the unread arguments column cannot block a
    # summary export, while the detail read still fails closed.
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                "UPDATE tool_approvals SET arguments_json = ? "
                "WHERE id = ?",
                ("{not json", approval.id),
            )
    finally:
        connection.close()

    summaries = repository.list_conversation_approval_summaries(
        conversation.id
    )
    assert [item.id for item in summaries] == [approval.id]
    assert summaries[0].status == "pending"
    assert not hasattr(summaries[0], "arguments")
    assert repository.count_conversation_approvals(
        conversation.id
    ) == 1
    assert repository.list_conversation_approval_summaries(
        conversation.id, limit=1, offset=1
    ) == []
    with pytest.raises(PersistenceError):
        repository.get_approval(approval.id)


def test_export_expiry_metadata_is_consistent(tmp_path):
    # Regression: list_tasks used to lazily expire a due approval
    # after the conversation metadata was read, so the export
    # showed the expired task/approval beside a pre-expiry
    # conversation.updated_at that no longer existed.
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        conversation, _task, approval = seed_conversation(
            repository
        )
        connection = sqlite3.connect(tmp_path / "agent.db")
        try:
            with connection:
                connection.execute(
                    "UPDATE conversations SET updated_at = ? "
                    "WHERE id = ?",
                    (
                        "2020-01-01T00:00:00+00:00",
                        conversation.id,
                    ),
                )
                connection.execute(
                    "UPDATE tool_approvals SET expires_at = ? "
                    "WHERE id = ?",
                    ("2020-01-02T00:00:00+00:00", approval.id),
                )
        finally:
            connection.close()

        payload = client.get(
            f"/conversations/{conversation.id}/export"
        ).json()

    (summary,) = payload["approvals"]
    assert summary["status"] == "failed"
    assert summary["error_code"] == "TOOL_APPROVAL_EXPIRED"
    parked = next(
        item
        for item in payload["tasks"]
        if item["status"] == "failed"
    )
    # Metadata, task, and approval all describe the post-expiry
    # state the export itself produced.
    assert payload["conversation"]["updated_at"].startswith(
        summary["updated_at"][:19]
    )
    assert parked["updated_at"].startswith(
        summary["updated_at"][:19]
    )
    assert not payload["conversation"]["updated_at"].startswith(
        "2020-"
    )


def test_export_snapshot_survives_concurrent_deletion(
    tmp_path, monkeypatch
):
    # Regression: the export assembled pages and totals from
    # separate transactions, so a deletion landing mid-export
    # produced a partial archive (pages present, totals zero).
    # Deleting from a second repository instance while the
    # snapshot is being read must yield the complete pre-delete
    # archive; the deletion itself still lands.
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        conversation = repository.create_conversation("Race")
        repository.add_message(conversation.id, "user", "one")
        repository.add_message(
            conversation.id, "assistant", "two"
        )
        task = repository.create_task(
            conversation.id, "one", "req-race"
        )
        repository.complete_task(
            task.id, output_text="two", steps=[], usage={},
            model_calls=1,
        )

        other = SQLiteRepository(str(tmp_path / "agent.db"))
        original = SQLiteRepository._message_from_row
        deleted = []

        def delete_mid_read(row):
            if not deleted:
                deleted.append(
                    other.delete_conversation(conversation.id)
                )
            return original(row)

        monkeypatch.setattr(
            SQLiteRepository,
            "_message_from_row",
            staticmethod(delete_mid_read),
        )
        response = client.get(
            f"/conversations/{conversation.id}/export"
        )
        monkeypatch.undo()
        after = client.get(f"/conversations/{conversation.id}")

    assert deleted and deleted[0] is not None
    assert response.status_code == 200
    payload = response.json()
    assert payload["conversation"]["id"] == conversation.id
    assert [m["content"] for m in payload["messages"]] == [
        "one",
        "two",
    ]
    assert payload["messages_total"] == 2
    assert payload["messages_truncated"] is False
    assert len(payload["tasks"]) == 1
    assert payload["tasks_total"] == 1
    assert payload["tasks_truncated"] is False
    # The concurrent deletion really happened afterwards.
    assert after.status_code == 404
