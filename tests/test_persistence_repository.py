import sqlite3

import pytest

from app.persistence import PersistenceError, SQLiteRepository


def test_repository_round_trip_survives_reconnect(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)

    conversation = repository.create_conversation("Week 5")
    user_message = repository.add_message(conversation.id, "user", "hello")
    assistant_message = repository.add_message(
        conversation.id,
        "assistant",
        "world",
    )
    task = repository.create_task(
        conversation.id,
        "hello",
        "request-123",
    )
    running = repository.mark_task_running(task.id)
    completed = repository.complete_task(
        task.id,
        output_text="world",
        steps=[{"step": 1, "tool": "calculator"}],
        usage={"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
        model_calls=1,
    )
    repository.close()

    reopened = SQLiteRepository(database)
    restored_conversation = reopened.get_conversation(conversation.id)
    restored_messages = reopened.list_messages(conversation.id)
    restored_task = reopened.get_task(task.id)

    assert restored_conversation is not None
    assert restored_conversation.title == "Week 5"
    assert [message.id for message in restored_messages] == [
        user_message.id,
        assistant_message.id,
    ]
    assert running.status == "running"
    assert completed.status == "completed"
    assert completed.started_at is not None
    assert completed.finished_at is not None
    assert restored_task is not None
    assert restored_task.status == "completed"
    assert restored_task.output_text == "world"
    assert restored_task.steps == [{"step": 1, "tool": "calculator"}]
    assert restored_task.usage["total_tokens"] == 3
    reopened.close()


def test_repository_enforces_foreign_keys_and_wraps_errors(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")

    with pytest.raises(PersistenceError, match="database operation failed"):
        repository.add_message("missing-conversation", "user", "hello")

    repository.close()


def test_task_can_fail_and_terminal_updates_are_idempotent(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation = repository.create_conversation()
    task = repository.create_task(conversation.id, "bad task", "request-fail")
    repository.mark_task_running(task.id)

    failed = repository.fail_task(
        task.id,
        error_code="TOOL_EXECUTION_FAILED",
        error_message="failed",
        model_calls=2,
    )
    failed_again = repository.fail_task(
        task.id,
        error_code="DIFFERENT",
        error_message="ignored",
    )

    assert failed.status == "failed"
    assert failed.error_code == "TOOL_EXECUTION_FAILED"
    assert failed.finished_at is not None
    assert failed_again.error_code == "TOOL_EXECUTION_FAILED"
    repository.close()


def test_list_orders_recent_conversations_and_messages(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    first = repository.create_conversation("First")
    second = repository.create_conversation("Second")
    repository.add_message(first.id, "user", "later activity")

    conversations = repository.list_conversations()
    messages = repository.list_messages(first.id)

    assert conversations[0].id == first.id
    assert second.id in {conversation.id for conversation in conversations}
    assert [message.content for message in messages] == ["later activity"]
    repository.close()


def test_invalid_database_path_raises_persistence_error(tmp_path):
    directory = tmp_path / "directory"
    directory.mkdir()
    repository = SQLiteRepository(directory)

    with pytest.raises(PersistenceError):
        repository.create_conversation()

    assert not isinstance(PersistenceError(), sqlite3.Error)
