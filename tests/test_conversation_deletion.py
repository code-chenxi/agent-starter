"""Conversation deletion: atomic cascade with an active-task guard.

``DELETE /conversations/{id}`` removes the conversation, its
messages, tasks, and approvals in one transaction.  While any task
is still active (``pending``/``running``/``awaiting_approval``) the
delete is refused with 409 ``CONVERSATION_BUSY`` and nothing is
removed; a missing conversation gets the uniform 404 envelope.
Tool idempotency records survive on purpose: they are the global
side-effect deduplication window, not conversation data.
"""

import asyncio
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.agent.execution import ConversationNotFoundError
from app.api.streaming import stream_with_disconnect
from app.core.config import Settings
from app.main import create_app
from app.persistence import (
    ConversationBusyError,
    PersistenceError,
    SQLiteRepository,
)


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def complete_turn(repository, text, conversation_id=None):
    conversation, task = repository.prepare_execution(
        text, "request-1", conversation_id
    )
    repository.complete_task_with_message(
        task.id,
        conversation.id,
        output_text=f"answer to {text}",
        steps=[],
        usage={},
        model_calls=1,
    )
    return conversation, task


def park_approval(repository, conversation_id):
    _conversation, task = repository.prepare_execution(
        "delete record-1", "request-2", conversation_id
    )
    approval = repository.create_approval_for_task(
        task.id,
        conversation_id,
        tool_call_id="call-1",
        tool_name="delete_record",
        arguments={"record_id": "record-1"},
        steps=[],
        usage={},
        model_calls=1,
    )
    return task, approval


def test_delete_cascades_atomically_and_reports_counts(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation, _task = complete_turn(repository, "hello")
    task, approval = park_approval(repository, conversation.id)
    repository.reject_approval(approval.id)
    other, _other_task = complete_turn(repository, "keep me")
    # A finished side-effect record linked to this conversation's
    # history must survive: it is the deduplication window.
    repository.claim_tool_operation(
        "op-key-1", "delete_record", '{"record_id":"record-1"}'
    )
    repository.finish_tool_operation(
        "op-key-1", status="completed", result="done"
    )

    with TestClient(application) as client:
        response = client.delete(
            f"/conversations/{conversation.id}",
            headers={"X-Request-ID": "delete-1"},
        )
        detail = client.get(f"/conversations/{conversation.id}")
        listing = client.get("/conversations")

    assert response.status_code == 200
    assert response.json() == {
        "deleted": True,
        "conversation_id": conversation.id,
        "deleted_counts": {"approvals": 1, "tasks": 2, "messages": 3},
    }
    # Gone for every reader, with the uniform 404 envelope.
    assert detail.status_code == 404
    assert detail.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
    assert [item["id"] for item in listing.json()] == [other.id]
    assert repository.get_conversation(conversation.id) is None
    assert repository.list_messages(conversation.id) == []
    assert repository.list_tasks(conversation.id) == []
    assert repository.get_task(task.id) is None
    assert repository.get_approval(approval.id) is None
    # The other conversation and the idempotency record are intact.
    assert repository.get_conversation(other.id) is not None
    assert len(repository.list_messages(other.id)) == 2
    operation = repository.get_tool_operation("op-key-1")
    assert operation is not None
    assert operation.status == "completed"


def test_delete_missing_conversation_uses_uniform_404(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        created = client.post("/conversations", json={"title": "x"})
        conversation_id = created.json()["id"]
        first = client.delete(f"/conversations/{conversation_id}")
        second = client.delete(
            f"/conversations/{conversation_id}",
            headers={"X-Request-ID": "delete-again"},
        )
        missing = client.delete("/conversations/never-existed")

    assert first.status_code == 200
    assert first.json()["deleted_counts"] == {
        "approvals": 0,
        "tasks": 0,
        "messages": 0,
    }
    for response in (second, missing):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == (
            "CONVERSATION_NOT_FOUND"
        )
    assert second.json()["error"]["request_id"] == "delete-again"


@pytest.mark.parametrize("status", ["pending", "running"])
def test_delete_with_active_task_conflicts_and_deletes_nothing(
    tmp_path, status
):
    application = make_app(tmp_path)
    repository = application.state.repository
    with TestClient(application) as client:
        # Seed after startup so reconciliation cannot fail the
        # active task before the delete is attempted.
        if status == "running":
            conversation, task = repository.prepare_execution(
                "still running", "request-1"
            )
        else:
            conversation = repository.create_conversation("pending")
            task = repository.create_task(
                conversation.id, "queued", "request-1"
            )
        response = client.delete(f"/conversations/{conversation.id}")
        detail = client.get(f"/conversations/{conversation.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_BUSY"
    assert detail.status_code == 200
    assert repository.get_task(task.id) is not None
    assert repository.get_conversation(conversation.id) is not None


def test_delete_with_awaiting_approval_conflicts(tmp_path):
    application = make_app(tmp_path)
    repository = application.state.repository
    conversation, _task = complete_turn(repository, "hello")
    task, approval = park_approval(repository, conversation.id)

    with TestClient(application) as client:
        response = client.delete(f"/conversations/{conversation.id}")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_BUSY"
    assert repository.get_conversation(conversation.id) is not None
    assert repository.get_approval(approval.id).status == "pending"
    assert repository.get_task(task.id).status == "awaiting_approval"

    # Once decided, the same conversation deletes cleanly.
    repository.reject_approval(approval.id)
    assert repository.delete_conversation(conversation.id) == {
        "approvals": 1,
        "tasks": 2,
        "messages": 3,
    }


def test_delete_after_approval_ttl_expires_succeeds(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, _task = complete_turn(repository, "hello")
    _task, approval = park_approval(repository, conversation.id)
    past = (
        datetime.now(timezone.utc) - timedelta(seconds=60)
    ).isoformat()
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        connection.execute(
            "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
            (past, approval.id),
        )
        connection.commit()
    finally:
        connection.close()

    # The due approval is lazily expired inside the delete
    # transaction (as in prepare), so it cannot block forever.
    assert repository.delete_conversation(conversation.id) == {
        "approvals": 1,
        "tasks": 2,
        "messages": 3,
    }
    assert repository.get_conversation(conversation.id) is None
    repository.close()


def test_repository_delete_busy_error_carries_active_task(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = repository.prepare_execution(
        "running", "request-1"
    )

    with pytest.raises(ConversationBusyError) as caught:
        repository.delete_conversation(conversation.id)

    assert caught.value.conversation_id == conversation.id
    assert caught.value.active_task_id == task.id
    assert caught.value.active_status == "running"
    assert repository.delete_conversation("missing") is None
    repository.close()


def test_delete_failure_rolls_back_every_row(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation, _task = complete_turn(repository, "hello")
    _task, approval = park_approval(repository, conversation.id)
    repository.reject_approval(approval.id)
    connection = sqlite3.connect(database)
    try:
        connection.execute(
            """
            CREATE TRIGGER fail_message_delete
            BEFORE DELETE ON messages
            BEGIN
                SELECT RAISE(ABORT, 'injected delete failure');
            END
            """
        )
        connection.commit()
    finally:
        connection.close()

    with pytest.raises(PersistenceError):
        repository.delete_conversation(conversation.id)

    # Approvals and tasks are deleted before messages in the
    # cascade; the rollback must restore all of them.
    assert repository.get_conversation(conversation.id) is not None
    assert len(repository.list_messages(conversation.id)) == 3
    assert len(repository.list_tasks(conversation.id)) == 2
    assert repository.get_approval(approval.id) is not None

    connection = sqlite3.connect(database)
    try:
        connection.execute("DROP TRIGGER fail_message_delete")
        connection.commit()
    finally:
        connection.close()
    assert repository.delete_conversation(conversation.id) is not None
    repository.close()


def test_delete_requires_api_token_when_auth_enabled(tmp_path):
    application = make_app(tmp_path, api_token="test-token-123")
    repository = application.state.repository
    conversation, _task = complete_turn(repository, "hello")

    with TestClient(application) as client:
        refused = client.delete(f"/conversations/{conversation.id}")
        assert repository.get_conversation(conversation.id) is not None
        allowed = client.delete(
            f"/conversations/{conversation.id}",
            headers={"Authorization": "Bearer test-token-123"},
        )

    assert refused.status_code == 401
    assert refused.json()["error"]["code"] == "UNAUTHORIZED"
    assert allowed.status_code == 200
    assert repository.get_conversation(conversation.id) is None


def test_delete_counts_toward_rate_limit(tmp_path):
    application = make_app(tmp_path, rate_limit_per_minute=1)

    with TestClient(application) as client:
        first = client.delete("/conversations/missing")
        second = client.delete("/conversations/missing")

    assert first.status_code == 404
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"


def test_stream_deleted_conversation_emits_not_found_sse():
    async def deleted_mid_stream():
        raise ConversationNotFoundError("gone")
        yield  # pragma: no cover - makes this an async generator

    class ConnectedRequest:
        async def is_disconnected(self):
            return False

    async def collect():
        return [
            chunk
            async for chunk in stream_with_disconnect(
                deleted_mid_stream(),
                ConnectedRequest(),
                request_id="stream-delete-1",
            )
        ]

    text = "".join(asyncio.run(collect()))
    assert "CONVERSATION_NOT_FOUND" in text
    assert "conversation_not_found" in text
    assert "INTERNAL_ERROR" not in text
