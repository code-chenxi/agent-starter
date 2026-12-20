import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor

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

    # A missing conversation is classified explicitly instead of
    # surfacing as a generic foreign-key storage failure.
    with pytest.raises(PersistenceError, match="conversation does not exist"):
        repository.add_message("missing-conversation", "user", "hello")
    assert repository.count_messages("missing-conversation") == 0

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


def test_completed_task_cannot_be_failed_by_a_late_update(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation = repository.create_conversation()
    task = repository.create_task(conversation.id, "finished", "request-done")
    repository.mark_task_running(task.id)
    completed = repository.complete_task(
        task.id,
        output_text="finished",
        steps=[{"step": 1, "status": "completed"}],
        usage={"total_tokens": 4},
        model_calls=2,
    )

    failed = repository.fail_task(
        task.id,
        error_code="CLIENT_DISCONNECTED",
        error_message="late cancellation",
        steps=[{"step": 99, "status": "failed"}],
        usage={"total_tokens": 99},
        model_calls=99,
    )

    assert failed.status == "completed"
    assert failed.output_text == "finished"
    assert failed.error_code is None
    assert failed.error_message is None
    assert failed.steps == [{"step": 1, "status": "completed"}]
    assert failed.usage == {"total_tokens": 4}
    assert failed.model_calls == 2
    assert failed.finished_at == completed.finished_at
    repository.close()


def test_failed_task_cannot_be_completed_by_a_late_update(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation = repository.create_conversation()
    task = repository.create_task(conversation.id, "failed", "request-failed")
    repository.mark_task_running(task.id)
    failed = repository.fail_task(
        task.id,
        error_code="TOOL_TIMEOUT",
        error_message="tool timed out",
        steps=[{"step": 1, "status": "failed"}],
        usage={"total_tokens": 6},
        model_calls=1,
    )

    completed = repository.complete_task(
        task.id,
        output_text="late output",
        steps=[{"step": 99, "status": "completed"}],
        usage={"total_tokens": 99},
        model_calls=99,
    )

    assert completed.status == "failed"
    assert completed.output_text is None
    assert completed.error_code == "TOOL_TIMEOUT"
    assert completed.error_message == "tool timed out"
    assert completed.steps == [{"step": 1, "status": "failed"}]
    assert completed.usage == {"total_tokens": 6}
    assert completed.model_calls == 1
    assert completed.finished_at == failed.finished_at
    repository.close()


def test_concurrent_terminal_updates_preserve_the_first_final_state(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation = repository.create_conversation()

    for index in range(20):
        task = repository.create_task(
            conversation.id,
            "race",
            f"request-race-{index}",
        )
        repository.mark_task_running(task.id)
        barrier = threading.Barrier(2)

        def complete(task_id: str = task.id) -> None:
            barrier.wait()
            repository.complete_task(
                task_id,
                output_text="completed",
                steps=[],
                usage={},
                model_calls=1,
            )

        def fail(task_id: str = task.id) -> None:
            barrier.wait()
            repository.fail_task(
                task_id,
                error_code="TOOL_TIMEOUT",
                error_message="timed out",
                model_calls=1,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(complete), pool.submit(fail)]
            for future in futures:
                future.result()

        final = repository.get_task(task.id)
        assert final is not None
        if final.status == "completed":
            assert final.output_text == "completed"
            assert final.error_code is None
        else:
            assert final.status == "failed"
            assert final.output_text is None
            assert final.error_code == "TOOL_TIMEOUT"

    repository.close()


@pytest.mark.parametrize("terminal_status", ["completed", "failed"])
def test_terminal_task_cannot_gain_a_pending_approval(
    tmp_path,
    terminal_status,
):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation = repository.create_conversation()
    task = repository.create_task(
        conversation.id,
        "terminal task",
        f"request-{terminal_status}",
    )
    repository.mark_task_running(task.id)
    if terminal_status == "completed":
        repository.complete_task(
            task.id,
            output_text="finished",
            steps=[],
            usage={},
            model_calls=1,
        )
    else:
        repository.fail_task(
            task.id,
            error_code="CLIENT_DISCONNECTED",
            error_message="late cancellation",
            model_calls=1,
        )

    with pytest.raises(
        PersistenceError,
        match="cannot transition to awaiting_approval",
    ):
        repository.create_approval_for_task(
            task.id,
            conversation.id,
            tool_call_id="call-terminal",
            tool_name="delete_record",
            arguments={"record_id": "terminal"},
            steps=[],
            usage={},
            model_calls=1,
        )

    final = repository.get_task(task.id)
    assert final is not None
    assert final.status == terminal_status
    assert repository.list_approvals(task.id) == []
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
