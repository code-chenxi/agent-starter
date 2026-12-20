import sqlite3
from unittest.mock import MagicMock

import pytest

from app.agent.execution import AgentExecutionStore, ConversationNotFoundError
from app.persistence import PersistenceError, SQLiteRepository


def _store(repository: SQLiteRepository) -> AgentExecutionStore:
    return AgentExecutionStore(MagicMock(), repository)


def _fail_message_inserts(database) -> None:
    """Inject a failure at the user-message insert inside prepare."""
    connection = sqlite3.connect(database)
    try:
        connection.execute(
            """
            CREATE TRIGGER fail_message_insert
            BEFORE INSERT ON messages
            BEGIN
                SELECT RAISE(ABORT, 'injected message failure');
            END
            """
        )
        connection.commit()
    finally:
        connection.close()


def test_prepare_failure_leaves_no_orphan_task_or_conversation(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    # Initialize the schema before installing the fault-injection trigger.
    assert repository.list_conversations() == []
    _fail_message_inserts(database)

    with pytest.raises(PersistenceError):
        _store(repository).prepare("hello", "request-1")

    assert repository.list_conversations() == []
    repository.close()


def test_prepare_failure_in_existing_conversation_leaves_no_task(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation = repository.create_conversation("existing")
    _fail_message_inserts(database)

    with pytest.raises(PersistenceError):
        _store(repository).prepare("hello", "request-2", conversation.id)

    assert repository.list_tasks(conversation.id) == []
    assert repository.list_messages(conversation.id) == []
    repository.close()


def test_prepare_missing_conversation_writes_nothing(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")

    with pytest.raises(ConversationNotFoundError):
        _store(repository).prepare("hello", "request-3", "missing-id")

    assert repository.list_conversations() == []
    repository.close()


def test_prepare_success_creates_running_task_and_user_message(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    store = _store(repository)

    context = store.prepare("first question", "request-4")
    task = repository.get_task(context.task_id)
    messages = repository.list_messages(context.conversation_id)

    assert task is not None
    assert task.status == "running"
    assert task.started_at is not None
    assert task.input_text == "first question"
    assert [(m.role, m.content) for m in messages] == [
        ("user", "first question")
    ]
    conversation = repository.get_conversation(context.conversation_id)
    assert conversation is not None
    assert conversation.title == "first question"

    # A follow-up prepares only once the first task is terminal:
    # while it is still running, prepare is a busy conflict (see
    # test_cross_process_conversation_guard.py).
    repository.complete_task_with_message(
        context.task_id,
        context.conversation_id,
        output_text="first answer",
        steps=[],
        usage={},
        model_calls=1,
    )
    second = store.prepare(
        "follow up", "request-5", context.conversation_id
    )
    assert second.conversation_id == context.conversation_id
    assert len(repository.list_tasks(context.conversation_id)) == 2
    assert [
        m.content
        for m in repository.list_messages(context.conversation_id)
    ] == ["first question", "first answer", "follow up"]
    repository.close()
