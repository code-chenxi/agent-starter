"""Approval decisions must serialize across processes, not 503.

The per-conversation turn lock only serializes within one process.
Two repository instances on one database file stand in for two
processes: reject used to read a ``pending`` approval in a deferred
transaction, lose to a racing approve claim, and then raise
``PersistenceError`` from its guarded UPDATE — reported by the API
as HTTP 503 even though storage was fine and the decision had
simply been won by approve.  Decision transactions now take the
write lock before their first read, so the loser re-reads the
winner's outcome and returns it idempotently.
"""

import asyncio
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel

from app.approvals import ApprovalService
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class DeleteArguments(BaseModel):
    record_id: str


def two_repositories(tmp_path, name="agent.db"):
    database = tmp_path / name
    return SQLiteRepository(database), SQLiteRepository(database)


def park_approval(repository):
    conversation, task = repository.prepare_execution(
        "delete it", "request-1"
    )
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id="call-1",
        tool_name="delete_record",
        arguments={"record_id": "record-1"},
        steps=[],
        usage={},
        model_calls=1,
    )
    return conversation, task, approval


def race(*calls):
    """Run calls concurrently from a common barrier; return results.

    Exceptions are returned as values so a racing loser that raises
    (the bug) fails the assertion with the exception visible.
    """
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


def test_reject_after_claim_returns_executing_unchanged(tmp_path):
    first, second = two_repositories(tmp_path)
    _conversation, task, approval = park_approval(first)

    claimed_approval, claimed = second.claim_approval(approval.id)
    assert claimed is True
    assert claimed_approval.status == "executing"

    rejected, rejected_task, changed = first.reject_approval(approval.id)
    assert changed is False
    assert rejected.status == "executing"
    assert rejected_task.status == "awaiting_approval"
    assert first.get_task(task.id).status == "awaiting_approval"
    first.close()
    second.close()


def test_claim_after_reject_returns_rejected_unclaimed(tmp_path):
    first, second = two_repositories(tmp_path)
    _conversation, _task, approval = park_approval(first)

    rejected, task, changed = second.reject_approval(approval.id)
    assert changed is True
    assert rejected.status == "rejected"
    assert task.status == "failed"
    assert task.error_code == "TOOL_APPROVAL_REJECTED"

    claimed_approval, claimed = first.claim_approval(approval.id)
    assert claimed is False
    assert claimed_approval.status == "rejected"
    first.close()
    second.close()


def decide_while_external_writer_holds_lock(tmp_path, update, decide):
    """Run ``decide`` while another connection holds an uncommitted
    decision update, then commit the external decision.

    Deterministic version of the race: the decider starts while the
    approval still reads ``pending`` and the winner's update is
    uncommitted.  A deferred decider reads ``pending``, blocks on
    its guarded UPDATE, and then loses it (the old 503); an
    immediate decider blocks before its first read and then
    observes the winner's committed outcome.
    """
    first, second = two_repositories(tmp_path)
    _conversation, task, approval = park_approval(first)
    external = sqlite3.connect(tmp_path / "agent.db", timeout=5)
    external.execute("PRAGMA busy_timeout=5000")
    external.execute("BEGIN IMMEDIATE")
    external.execute(update, (approval.id,))

    outcome: dict[str, object] = {}

    def run_decide():
        try:
            outcome["result"] = decide(second, approval.id)
        except Exception as exc:  # noqa: BLE001 - asserted below
            outcome["result"] = exc

    thread = threading.Thread(target=run_decide)
    thread.start()
    # Let the decider reach its blocking point (first read done in
    # the deferred shape; BEGIN IMMEDIATE in the immediate shape)
    # before the winner commits.
    time.sleep(0.5)
    external.commit()
    external.close()
    thread.join(timeout=10)
    assert not thread.is_alive()
    assert not isinstance(outcome["result"], Exception), repr(
        outcome["result"]
    )
    return first, second, task, approval, outcome["result"]


def test_reject_losing_to_inflight_claim_returns_executing(tmp_path):
    first, second, task, _approval, result = (
        decide_while_external_writer_holds_lock(
            tmp_path,
            "UPDATE tool_approvals SET status = 'executing' WHERE id = ?",
            lambda repository, approval_id: repository.reject_approval(
                approval_id
            ),
        )
    )
    rejected, rejected_task, changed = result
    assert changed is False
    assert rejected.status == "executing"
    assert rejected_task.status == "awaiting_approval"
    assert first.get_task(task.id).status == "awaiting_approval"
    first.close()
    second.close()


def test_claim_losing_to_inflight_reject_returns_rejected(tmp_path):
    first, second, task, approval, result = (
        decide_while_external_writer_holds_lock(
            tmp_path,
            "UPDATE tool_approvals SET status = 'rejected' WHERE id = ?",
            lambda repository, approval_id: repository.claim_approval(
                approval_id
            ),
        )
    )
    # The external writer only flipped the approval (a full reject
    # also fails the task in the same transaction); the claim must
    # still observe the rejection and not claim.
    claimed_approval, claimed = result
    assert claimed is False
    assert claimed_approval.status == "rejected"
    assert first.get_approval(approval.id).status == "rejected"
    first.close()
    second.close()


def test_reject_vs_claim_race_has_exactly_one_winner(tmp_path):
    for round_index in range(40):
        first, second = two_repositories(
            tmp_path, name=f"race-{round_index}.db"
        )
        _conversation, task, approval = park_approval(first)

        (rejected, rejected_task, reject_changed), (
            claimed_approval,
            claimed,
        ) = race(
            lambda: first.reject_approval(approval.id),
            lambda: second.claim_approval(approval.id),
        )

        # Exactly one side wins; the loser observes the winner's
        # outcome instead of raising a persistence failure.
        assert reject_changed is not claimed
        final = first.get_approval(approval.id)
        final_task = first.get_task(task.id)
        if claimed:
            assert final.status == "executing"
            assert claimed_approval.status == "executing"
            assert rejected.status == "executing"
            assert final_task.status == "awaiting_approval"
        else:
            assert final.status == "rejected"
            assert claimed_approval.status == "rejected"
            assert rejected.status == "rejected"
            assert rejected_task.status == "failed"
            assert final_task.status == "failed"
            assert final_task.error_code == "TOOL_APPROVAL_REJECTED"
        first.close()
        second.close()


def test_reject_vs_reject_race_is_idempotent(tmp_path):
    for round_index in range(20):
        first, second = two_repositories(
            tmp_path, name=f"reject-{round_index}.db"
        )
        _conversation, task, approval = park_approval(first)

        results = race(
            lambda: first.reject_approval(approval.id),
            lambda: second.reject_approval(approval.id),
        )

        assert sorted(result[2] for result in results) == [False, True]
        assert all(result[0].status == "rejected" for result in results)
        assert first.get_task(task.id).status == "failed"
        first.close()
        second.close()


def test_claim_vs_claim_race_claims_once(tmp_path):
    for round_index in range(20):
        first, second = two_repositories(
            tmp_path, name=f"claim-{round_index}.db"
        )
        _conversation, _task, approval = park_approval(first)

        results = race(
            lambda: first.claim_approval(approval.id),
            lambda: second.claim_approval(approval.id),
        )

        assert sorted(result[1] for result in results) == [False, True]
        assert all(
            result[0].status == "executing" for result in results
        )
        first.close()
        second.close()


def test_expired_approval_decision_race_reports_expiry(tmp_path):
    for round_index in range(20):
        first, second = two_repositories(
            tmp_path, name=f"expiry-{round_index}.db"
        )
        _conversation, task, approval = park_approval(first)
        expired_at = datetime.now(timezone.utc) - timedelta(seconds=60)
        first._execute(
            "UPDATE tool_approvals SET expires_at = ? WHERE id = ?",
            (expired_at.isoformat(), approval.id),
        )

        (rejected, _task, _changed), (claimed_approval, claimed) = race(
            lambda: first.reject_approval(approval.id),
            lambda: second.claim_approval(approval.id),
        )

        # Whichever side expires it, both observe the terminal
        # expiry outcome; neither executes nor reports storage
        # failure.
        assert claimed is False
        assert rejected.status == "failed"
        assert rejected.error_code == "TOOL_APPROVAL_EXPIRED"
        assert claimed_approval.status == "failed"
        assert claimed_approval.error_code == "TOOL_APPROVAL_EXPIRED"
        final_task = first.get_task(task.id)
        assert final_task.status == "failed"
        assert final_task.error_code == "TOOL_APPROVAL_EXPIRED"
        first.close()
        second.close()


def test_duplicate_finalize_race_inserts_one_message(tmp_path):
    for round_index in range(20):
        first, second = two_repositories(
            tmp_path, name=f"finalize-{round_index}.db"
        )
        conversation, task, approval = park_approval(first)
        _claimed_approval, claimed = first.claim_approval(approval.id)
        assert claimed is True
        # Decision recorded, task not yet finalized (crash window):
        # both processes reconcile concurrently.
        first.finish_approval(
            approval.id, status="approved", result="deleted"
        )

        results = race(
            lambda: first.finalize_approval_task(approval.id),
            lambda: second.finalize_approval_task(approval.id),
        )

        assert sorted(result[2] for result in results) == [False, True]
        assert all(result[1].status == "completed" for result in results)
        assistant = [
            message
            for message in first.list_messages(conversation.id)
            if message.role == "assistant"
        ]
        assert [message.content for message in assistant] == ["deleted"]
        assert first.get_task(task.id).status == "completed"
        first.close()
        second.close()


def test_approve_vs_reject_service_race_executes_at_most_once(tmp_path):
    for round_index in range(20):
        first, second = two_repositories(
            tmp_path, name=f"service-{round_index}.db"
        )
        _conversation, task, approval = park_approval(first)
        calls: list[str] = []

        def delete(record_id: str) -> str:
            calls.append(record_id)
            return "deleted"

        registry = ToolRegistry()
        registry.register(
            ToolSpec(
                name="delete_record",
                description="Delete a record after approval.",
                arguments_model=DeleteArguments,
                handler=delete,
                requires_approval=True,
                side_effect=True,
            )
        )
        approver = ApprovalService(first, registry)
        rejecter = ApprovalService(second, registry)

        (approved, approved_task), (rejected, _rejected_task) = race(
            lambda: asyncio.run(approver.approve(approval.id)),
            lambda: rejecter.reject(approval.id),
        )

        final = first.get_approval(approval.id)
        final_task = first.get_task(task.id)
        if final.status == "approved":
            # Approve won: the tool ran exactly once and the task
            # completed; reject observed the claim/decision.
            assert calls == ["record-1"]
            assert approved.status == "approved"
            assert approved_task.status == "completed"
            assert rejected.status in {"executing", "approved"}
            assert final_task.status == "completed"
        else:
            # Reject won: the tool never ran and approve observed
            # the rejection instead of failing.
            assert final.status == "rejected"
            assert calls == []
            assert approved.status == "rejected"
            assert rejected.status == "rejected"
            assert final_task.status == "failed"
            assert final_task.error_code == "TOOL_APPROVAL_REJECTED"
        first.close()
        second.close()
