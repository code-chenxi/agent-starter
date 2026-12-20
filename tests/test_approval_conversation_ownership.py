"""Approval parking must validate conversation ownership.

``create_approval_for_task`` read only the task status and inserted
the approval row with whatever ``conversation_id`` the caller
passed, so parking a task from conversation A under conversation B
succeeded and attached the approval (and every later
expiry/finalize timestamp update) to the wrong conversation.  A
nonexistent conversation id failed only incidentally via the
foreign-key constraint with a generic storage error.  Ownership is
now checked inside the parking transaction before any write —
including the duplicate-parking path — mirroring
``complete_task_with_message``.
"""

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


def running_task(repository, conversation_id):
    task = repository.create_task(conversation_id, "delete it", "request-1")
    repository.mark_task_running(task.id)
    return task


@pytest.mark.parametrize("wrong", ["other-conversation", "missing-conversation"])
def test_parking_under_wrong_conversation_fails_closed(tmp_path, wrong):
    repository = SQLiteRepository(tmp_path / "agent.db")
    owner = repository.create_conversation("Owner")
    other = repository.create_conversation("Other")
    task = running_task(repository, owner.id)
    wrong_id = other.id if wrong == "other-conversation" else "no-such-id"

    with pytest.raises(
        PersistenceError,
        match="task does not belong to the conversation",
    ):
        repository.create_approval_for_task(task.id, wrong_id, **PARKING)

    final = repository.get_task(task.id)
    assert final is not None
    assert final.status == "running"
    assert final.conversation_id == owner.id
    assert final.steps == []
    assert final.usage == {}
    assert final.model_calls == 0
    assert repository.list_approvals(task.id) == []
    repository.close()


def test_duplicate_parking_under_wrong_conversation_raises(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    owner = repository.create_conversation("Owner")
    other = repository.create_conversation("Other")
    task = running_task(repository, owner.id)
    approval = repository.create_approval_for_task(task.id, owner.id, **PARKING)
    assert approval.conversation_id == owner.id

    # The same tool call naming the wrong conversation must not be
    # treated as an idempotent duplicate returning the approval.
    with pytest.raises(
        PersistenceError,
        match="task does not belong to the conversation",
    ):
        repository.create_approval_for_task(task.id, other.id, **PARKING)

    # The correct duplicate still returns the existing approval.
    duplicate = repository.create_approval_for_task(task.id, owner.id, **PARKING)
    assert duplicate.id == approval.id
    assert [row.id for row in repository.list_approvals(task.id)] == [
        approval.id
    ]
    repository.close()
