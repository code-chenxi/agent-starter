"""Duplicate completion/parking must be idempotent under concurrency.

Repeating ``complete_task_with_message`` for a completed task was
already a documented no-op, but a concurrent duplicate in another
process read ``running``, lost its guarded UPDATE after inserting,
and raised ``PersistenceError`` (HTTP 503) for a completion that
had actually succeeded.  Duplicate ``create_approval_for_task``
for the same tool call raised the same way concurrently, and even
sequentially, so parking was not retry-idempotent at all.  Both
transactions are now immediate and the loser re-reads the winner's
outcome: ``changed=False`` / the existing approval, exactly one
assistant message / approval row.  A genuinely different approval
for a parked task still fails closed.
"""

import sqlite3
import threading
import time

import pytest

from app.persistence import PersistenceError, SQLiteRepository

PARKING = dict(
    tool_call_id="call-1",
    tool_name="delete_record",
    arguments={"record_id": "record-1"},
    steps=[{"step": 1, "status": "pending_approval"}],
    usage={"total_tokens": 3},
    model_calls=1,
)


def two_repositories(tmp_path, name="agent.db"):
    database = tmp_path / name
    return SQLiteRepository(database), SQLiteRepository(database)


def race(*calls):
    barrier = threading.Barrier(len(calls))
    results: list[object] = [None] * len(calls)

    def run(index, call):
        barrier.wait()
        try:
            results[index] = call()
        except Exception as exc:  # noqa: BLE001 - asserted by caller
            results[index] = exc

    threads = [
        threading.Thread(target=run, args=(index, call))
        for index, call in enumerate(calls)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    for result in results:
        assert not isinstance(result, Exception), repr(result)
    return results


def run_while_external_writer_holds_lock(tmp_path, statements, call):
    """Start ``call`` while the winner's transition is uncommitted.

    Deterministic duplicate race: the duplicate begins while the
    task still reads ``running``.  A deferred duplicate blocks on
    its first write and then loses its guarded UPDATE (the old
    503); an immediate duplicate blocks before its first read and
    then observes the winner's committed state.
    """
    external = sqlite3.connect(tmp_path / "agent.db", timeout=5)
    external.execute("PRAGMA busy_timeout=5000")
    external.execute("BEGIN IMMEDIATE")
    for statement, parameters in statements:
        external.execute(statement, parameters)

    outcome: dict[str, object] = {}

    def run_call():
        try:
            outcome["result"] = call()
        except Exception as exc:  # noqa: BLE001 - asserted below
            outcome["result"] = exc

    thread = threading.Thread(target=run_call)
    thread.start()
    time.sleep(0.5)
    external.commit()
    external.close()
    thread.join(timeout=10)
    assert not thread.is_alive()
    assert not isinstance(outcome["result"], Exception), repr(
        outcome["result"]
    )
    return outcome["result"]


def test_duplicate_completion_losing_to_inflight_winner(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("question", "request-1")

    completed, changed = run_while_external_writer_holds_lock(
        tmp_path,
        [
            (
                "INSERT INTO messages (id, conversation_id, role,"
                " content, created_at) VALUES ('winner-message', ?,"
                " 'assistant', 'answer', '2026-01-01')",
                (conversation.id,),
            ),
            (
                "UPDATE agent_tasks SET status = 'completed',"
                " output_text = 'answer' WHERE id = ?",
                (task.id,),
            ),
        ],
        lambda: second.complete_task_with_message(
            task.id,
            conversation.id,
            output_text="answer",
            steps=[],
            usage={},
            model_calls=1,
        ),
    )

    assert changed is False
    assert completed.status == "completed"
    assert completed.output_text == "answer"
    assistant = [
        message
        for message in first.list_messages(conversation.id)
        if message.role == "assistant"
    ]
    assert [message.content for message in assistant] == ["answer"]
    first.close()
    second.close()


def test_duplicate_parking_losing_to_inflight_winner(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("delete it", "request-1")

    approval = run_while_external_writer_holds_lock(
        tmp_path,
        [
            (
                "UPDATE agent_tasks SET status = 'awaiting_approval'"
                " WHERE id = ?",
                (task.id,),
            ),
            (
                "INSERT INTO tool_approvals (id, task_id,"
                " conversation_id, tool_call_id, tool_name,"
                " arguments_json, status, created_at, updated_at,"
                " expires_at) VALUES ('winner-approval', ?, ?,"
                " 'call-1', 'delete_record',"
                " '{\"record_id\": \"record-1\"}', 'pending',"
                " '2026-01-01', '2026-01-01', '2999-01-01')",
                (task.id, conversation.id),
            ),
        ],
        lambda: second.create_approval_for_task(
            task.id, conversation.id, **PARKING
        ),
    )

    assert approval.id == "winner-approval"
    assert approval.status == "pending"
    assert [row.id for row in first.list_approvals(task.id)] == [
        "winner-approval"
    ]
    assert first.get_task(task.id).status == "awaiting_approval"
    first.close()
    second.close()


def test_sequential_duplicate_parking_returns_existing(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = repository.prepare_execution(
        "delete it", "request-1"
    )
    first = repository.create_approval_for_task(
        task.id, conversation.id, **PARKING
    )

    # A retry carrying different steps/usage is still the same
    # parking: the recorded approval and task state stand.
    duplicate = repository.create_approval_for_task(
        task.id,
        conversation.id,
        **{**PARKING, "steps": [], "usage": {}, "model_calls": 9},
    )

    assert duplicate.id == first.id
    assert duplicate.status == "pending"
    assert [row.id for row in repository.list_approvals(task.id)] == [
        first.id
    ]
    parked = repository.get_task(task.id)
    assert parked.status == "awaiting_approval"
    assert parked.steps == PARKING["steps"]
    assert parked.model_calls == 1
    repository.close()


def test_duplicate_completion_race_completes_once(tmp_path):
    for round_index in range(30):
        first, second = two_repositories(
            tmp_path, name=f"complete-{round_index}.db"
        )
        conversation, task = first.prepare_execution(
            "question", "request-1"
        )
        complete = lambda repository: (  # noqa: E731
            repository.complete_task_with_message(
                task.id,
                conversation.id,
                output_text="answer",
                steps=[],
                usage={},
                model_calls=1,
            )
        )

        results = race(
            lambda: complete(first),
            lambda: complete(second),
        )

        assert sorted(result[1] for result in results) == [False, True]
        assert all(result[0].status == "completed" for result in results)
        assistant = [
            message
            for message in first.list_messages(conversation.id)
            if message.role == "assistant"
        ]
        assert [message.content for message in assistant] == ["answer"]
        first.close()
        second.close()


def test_duplicate_parking_race_parks_once(tmp_path):
    for round_index in range(30):
        first, second = two_repositories(
            tmp_path, name=f"park-{round_index}.db"
        )
        conversation, task = first.prepare_execution(
            "delete it", "request-1"
        )

        results = race(
            lambda: first.create_approval_for_task(
                task.id, conversation.id, **PARKING
            ),
            lambda: second.create_approval_for_task(
                task.id, conversation.id, **PARKING
            ),
        )

        assert results[0].id == results[1].id
        assert all(result.status == "pending" for result in results)
        assert len(first.list_approvals(task.id)) == 1
        assert first.get_task(task.id).status == "awaiting_approval"
        first.close()
        second.close()


@pytest.mark.parametrize(
    "override",
    [
        {"tool_call_id": "call-2"},
        {"tool_name": "delete_other"},
        {"arguments": {"record_id": "record-2"}},
    ],
)
def test_conflicting_parking_for_parked_task_fails_closed(
    tmp_path, override
):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = repository.prepare_execution(
        "delete it", "request-1"
    )
    first = repository.create_approval_for_task(
        task.id, conversation.id, **PARKING
    )

    with pytest.raises(
        PersistenceError,
        match="cannot transition to awaiting_approval",
    ):
        repository.create_approval_for_task(
            task.id, conversation.id, **{**PARKING, **override}
        )

    assert [row.id for row in repository.list_approvals(task.id)] == [
        first.id
    ]
    assert repository.get_task(task.id).status == "awaiting_approval"
    repository.close()


def test_duplicate_parking_after_reject_still_raises(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = repository.prepare_execution(
        "delete it", "request-1"
    )
    approval = repository.create_approval_for_task(
        task.id, conversation.id, **PARKING
    )
    repository.reject_approval(approval.id)
    assert repository.get_task(task.id).status == "failed"

    with pytest.raises(
        PersistenceError,
        match="cannot transition to awaiting_approval",
    ):
        repository.create_approval_for_task(
            task.id, conversation.id, **PARKING
        )
    assert len(repository.list_approvals(task.id)) == 1
    repository.close()


def test_duplicate_parking_while_executing_returns_existing(tmp_path):
    first, second = two_repositories(tmp_path)
    conversation, task = first.prepare_execution("delete it", "request-1")
    approval = first.create_approval_for_task(
        task.id, conversation.id, **PARKING
    )
    _claimed_approval, claimed = second.claim_approval(approval.id)
    assert claimed is True

    duplicate = first.create_approval_for_task(
        task.id, conversation.id, **PARKING
    )

    assert duplicate.id == approval.id
    assert duplicate.status == "executing"
    assert len(first.list_approvals(task.id)) == 1
    first.close()
    second.close()
