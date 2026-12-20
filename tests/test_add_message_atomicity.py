"""``add_message`` must be atomic and validate the conversation.

The message insert and the conversation ``updated_at`` update used
to commit as two separate transactions with no existence check, so
a failure in the update left the message persisted behind a raised
``PersistenceError`` — retrying duplicated it and conversation
ordering never moved — and a missing conversation surfaced only as
a generic foreign-key storage failure.  Check, insert, and update
now land in one immediate transaction.
"""

import sqlite3
import threading

import pytest

from app.persistence import PersistenceError, SQLiteRepository


def test_add_message_to_missing_conversation_writes_nothing(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")

    with pytest.raises(PersistenceError, match="conversation does not exist"):
        repository.add_message("no-such-id", "user", "hello")

    assert repository.count_messages("no-such-id") == 0
    assert repository.list_messages("no-such-id") == []
    repository.close()


def test_failed_timestamp_update_rolls_back_the_message(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation = repository.create_conversation("Atomic")
    before = repository.get_conversation(conversation.id)
    assert before is not None

    external = sqlite3.connect(database)
    external.execute(
        """
        CREATE TRIGGER fail_conversation_update
        BEFORE UPDATE ON conversations
        BEGIN
            SELECT RAISE(ABORT, 'forced failure');
        END
        """
    )
    external.commit()
    try:
        with pytest.raises(PersistenceError):
            repository.add_message(conversation.id, "user", "hello")
        # Nothing persisted behind the error, so a retry is safe.
        assert repository.count_messages(conversation.id) == 0
    finally:
        external.execute("DROP TRIGGER fail_conversation_update")
        external.commit()
        external.close()

    message = repository.add_message(conversation.id, "user", "hello")
    assert message.content == "hello"
    assert repository.count_messages(conversation.id) == 1
    after = repository.get_conversation(conversation.id)
    assert after is not None
    assert after.updated_at >= before.updated_at
    repository.close()


def test_concurrent_add_message_from_two_instances_lands_once_each(tmp_path):
    database = tmp_path / "agent.db"
    first = SQLiteRepository(database)
    second = SQLiteRepository(database)
    conversation = first.create_conversation("Concurrent")
    barrier = threading.Barrier(2)
    errors: list[Exception] = []

    def add(repository, prefix):
        barrier.wait()
        try:
            for index in range(10):
                repository.add_message(
                    conversation.id, "user", f"{prefix}-{index}"
                )
        except Exception as exc:  # noqa: BLE001 - asserted by caller
            errors.append(exc)

    threads = [
        threading.Thread(target=add, args=(first, "a")),
        threading.Thread(target=add, args=(second, "b")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert errors == []
    contents = [m.content for m in first.list_messages(conversation.id)]
    assert sorted(contents) == sorted(
        [f"a-{index}" for index in range(10)]
        + [f"b-{index}" for index in range(10)]
    )
    first.close()
    second.close()
