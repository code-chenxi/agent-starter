"""Prepare must refuse a second active task in one conversation.

The per-conversation turn lock only serializes within one
process.  Two repository instances on one database file stand in
for two processes: without a database-level guard both prepares
succeed, both user messages persist up front, and history
interleaves in completion order.  The guard also covers a task
parked in ``awaiting_approval`` so the approval's assistant
message cannot land after a later turn.
"""

import threading
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import ConversationBusyError, SQLiteRepository


def two_repositories(tmp_path):
    database = tmp_path / "agent.db"
    first = SQLiteRepository(database)
    second = SQLiteRepository(database)
    return first, second


def messages_of(repository, conversation_id):
    return [
        (message.role, message.content)
        for message in repository.list_messages(conversation_id)
    ]


def park_approval(repository, task_id, conversation_id):
    return repository.create_approval_for_task(
        task_id,
        conversation_id,
        tool_call_id="call-1",
        tool_name="delete_record",
        arguments={"record_id": "record-1"},
        steps=[],
        usage={},
        model_calls=1,
    )


def test_second_prepare_while_running_conflicts_and_writes_nothing(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("first", "request-1")

    with pytest.raises(ConversationBusyError) as caught:
        second.prepare_execution("second", "request-2", conversation.id)

    assert caught.value.conversation_id == conversation.id
    assert caught.value.active_task_id == task.id
    assert caught.value.active_status == "running"
    # The refused turn persisted neither a task nor its message.
    assert [t.id for t in second.list_tasks(conversation.id)] == [task.id]
    assert messages_of(second, conversation.id) == [("user", "first")]
    first.close()
    second.close()


def test_prepare_after_completion_succeeds(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("first", "request-1")
    first.complete_task_with_message(
        task.id,
        conversation.id,
        output_text="answer-first",
        steps=[],
        usage={},
        model_calls=1,
    )

    _conversation, follow_up = second.prepare_execution(
        "second", "request-2", conversation.id
    )

    assert follow_up.status == "running"
    assert messages_of(second, conversation.id) == [
        ("user", "first"),
        ("assistant", "answer-first"),
        ("user", "second"),
    ]
    first.close()
    second.close()


def test_prepare_while_awaiting_approval_conflicts_until_rejected(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("delete it", "request-1")
    approval = park_approval(first, task.id, conversation.id)
    assert first.get_task(task.id).status == "awaiting_approval"

    with pytest.raises(ConversationBusyError) as caught:
        second.prepare_execution("meanwhile", "request-2", conversation.id)
    assert caught.value.active_status == "awaiting_approval"
    assert messages_of(second, conversation.id) == [("user", "delete it")]

    # Rejecting terminalizes the awaiting task; the conversation
    # accepts new turns again.
    second.reject_approval(
        approval.id,
        error_code="TOOL_APPROVAL_REJECTED",
        error_message="User rejected the pending tool action",
        stale_error_code="TOOL_APPROVAL_STALE",
        stale_error_message="task is no longer awaiting approval",
    )
    _conversation, follow_up = second.prepare_execution(
        "meanwhile", "request-3", conversation.id
    )
    assert follow_up.status == "running"
    first.close()
    second.close()


def test_expired_approval_does_not_block_prepare(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("delete it", "request-1")
    approval = park_approval(first, task.id, conversation.id)
    expired_at = datetime.now(timezone.utc) - timedelta(seconds=60)
    first._execute(
        "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
        (expired_at.isoformat(), approval.id),
    )

    # Prepare lazily expires the due approval in its own
    # transaction instead of conflicting forever.
    _conversation, follow_up = second.prepare_execution(
        "next", "request-2", conversation.id
    )

    assert follow_up.status == "running"
    expired_task = second.get_task(task.id)
    assert expired_task.status == "failed"
    assert expired_task.error_code == "TOOL_APPROVAL_EXPIRED"
    assert second.get_approval(approval.id).status == "failed"
    first.close()
    second.close()


def test_concurrent_prepares_from_two_instances_exactly_one_wins(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation = first.create_conversation("chat")
    barrier = threading.Barrier(2)
    outcomes: list[str] = []

    def prepare(repository, text, request_id):
        barrier.wait(timeout=5)
        try:
            repository.prepare_execution(text, request_id, conversation.id)
        except ConversationBusyError:
            outcomes.append("busy")
        else:
            outcomes.append("prepared")

    threads = [
        threading.Thread(
            target=prepare, args=(first, "first", "request-1")
        ),
        threading.Thread(
            target=prepare, args=(second, "second", "request-2")
        ),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert sorted(outcomes) == ["busy", "prepared"]
    assert len(first.list_tasks(conversation.id)) == 1
    assert len(messages_of(first, conversation.id)) == 1
    first.close()
    second.close()


def test_different_and_new_conversations_are_not_blocked(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, _task = first.prepare_execution("first", "request-1")
    other = second.create_conversation("other")

    _c, other_task = second.prepare_execution(
        "elsewhere", "request-2", other.id
    )
    new_conversation, new_task = second.prepare_execution(
        "brand new", "request-3"
    )

    assert other_task.status == "running"
    assert new_task.status == "running"
    assert new_conversation.id != conversation.id
    first.close()
    second.close()


def test_missing_conversation_still_returns_none(tmp_path):
    first, _second = two_repositories(tmp_path)
    assert first.prepare_execution("hi", "request-1", "missing-id") is None
    first.close()


def make_client(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    application = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
        repository=repository,
    )
    return repository, application


def test_api_agent_returns_409_conversation_busy(tmp_path):
    repository, application = make_client(tmp_path)
    # An active task prepared through another instance, as a
    # second process would hold it.
    other = SQLiteRepository(tmp_path / "agent.db")
    conversation, _task = other.prepare_execution("first", "request-1")

    # No lifespan: startup reconciliation would (by design, under
    # the single-process deployment assumption) fail the other
    # instance's running task before serving.
    response = TestClient(application).post(
        "/agent",
        json={"text": "second", "conversation_id": conversation.id},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONVERSATION_BUSY"
    assert messages_of(repository, conversation.id) == [("user", "first")]
    other.close()
    repository.close()


def test_api_stream_emits_conversation_busy_sse_error(tmp_path):
    repository, application = make_client(tmp_path)
    other = SQLiteRepository(tmp_path / "agent.db")
    conversation, _task = other.prepare_execution("first", "request-1")

    response = TestClient(application).post(
        "/agent/stream",
        json={"text": "second", "conversation_id": conversation.id},
    )

    assert response.status_code == 200
    assert "CONVERSATION_BUSY" in response.text
    assert "INTERNAL_ERROR" not in response.text
    assert messages_of(repository, conversation.id) == [("user", "first")]
    other.close()
    repository.close()
