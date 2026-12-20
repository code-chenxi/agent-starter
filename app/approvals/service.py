"""Execute or reject pending high-risk tool calls after human review."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, time, timezone
from decimal import Decimal
from enum import Enum
import hashlib
import json
import logging
import math
from pathlib import Path
from time import perf_counter
import unicodedata
from uuid import UUID

from app.agent.runtime import (
    DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
    DEFAULT_MAX_TOOL_RESULT_CHARS,
    log_text_truncated,
    serialize_arguments,
    summarize_arguments,
    truncate_text,
    validate_max_tool_argument_chars,
    validate_max_tool_result_chars,
)
from app.core.auth import ANONYMOUS_PRINCIPAL
from app.core.errors import agent_step_error_spec
from app.core.shutdown import is_shutdown_cancelled
from app.observability.context import bind_task_id
from app.observability.logging import log_event
from app.observability.metrics import MetricsRegistry
from app.persistence import (
    AgentTaskRecord,
    PersistenceError,
    SQLiteRepository,
    ToolApprovalRecord,
)
from app.tools.registry import (
    ToolArgumentsError,
    ToolRegistry,
    ToolTimeoutError,
)

logger = logging.getLogger(__name__)


class ApprovalNotFoundError(Exception):
    pass


def _normalize(value: object) -> object:
    """Return a JSON-ready form where equal executions compare equal.

    Strings are NFC-normalized, integral floats unify with ints
    (``1.0`` -> ``1``, ``-0.0`` -> ``0``), and sets become lists sorted
    by their canonical form.  Semantically different values stay
    distinct: ``"1"`` vs ``1`` and ``True`` vs ``1`` never merge.
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isfinite(value) and value.is_integer():
            # int() of an integral float is exact, so this only ever
            # merges numerically equal values.
            return int(value)
        # Non-integral floats serialize with a stable shortest
        # round-trip repr; non-finite values keep their distinct
        # Infinity/-Infinity/NaN tokens.
        return value
    if isinstance(value, Decimal):
        if value.is_finite() and value == value.to_integral_value():
            return int(value)
        # Keep full precision instead of rounding through float.
        return ["__decimal__", format(value.normalize(), "f")]
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, Enum):
        return _normalize(value.value)
    if isinstance(value, dict):
        normalized: dict[str, object] = {}
        for key in sorted(value, key=repr):
            normalized[unicodedata.normalize("NFC", str(key))] = _normalize(
                value[key]
            )
        return normalized
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    if isinstance(value, (set, frozenset)):
        items = [_normalize(item) for item in value]
        return sorted(items, key=_canonical_json)
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc)
        return value.isoformat()
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return ["__bytes__", bytes(value).hex()]
    if isinstance(value, Path):
        return unicodedata.normalize("NFC", str(value))
    raise TypeError(f"cannot canonicalize {type(value).__name__}")


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _canonical_arguments(arguments: dict[str, object]) -> str:
    return _canonical_json(_normalize(arguments))


def _operation_key(tool_name: str, arguments_json: str) -> str:
    digest = hashlib.sha256(arguments_json.encode("utf-8")).hexdigest()
    return f"{tool_name}:{digest}"


def _execution_failure(exc: Exception) -> tuple[str, str]:
    spec = agent_step_error_spec(
        "TOOL_ARGUMENTS_INVALID"
        if isinstance(exc, ToolArgumentsError)
        else "TOOL_EXECUTION_FAILED"
    )
    if isinstance(exc, ToolTimeoutError):
        spec = agent_step_error_spec("TOOL_TIMEOUT")
    return spec.code, spec.message


def _unknown_outcome_failure() -> tuple[str, str]:
    """Failure recorded when a side effect may still land.

    A timed-out or cancelled synchronous handler keeps running in its
    worker thread and may complete its side effect after the failure
    is reported, and even an async handler may have acted before the
    timeout.  The outcome is unknown, not a known failure: the claim
    stays terminal so the effect is never re-executed, and the
    recorded message tells the operator to verify instead of retry.
    """
    spec = agent_step_error_spec("TOOL_OPERATION_OUTCOME_UNKNOWN")
    return spec.code, spec.message


class ApprovalService:
    def __init__(
        self,
        repository: SQLiteRepository,
        registry: ToolRegistry,
        *,
        max_tool_result_chars: int = DEFAULT_MAX_TOOL_RESULT_CHARS,
        max_tool_argument_chars: int = DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
        metrics: MetricsRegistry | None = None,
    ) -> None:
        self.repository = repository
        self.registry = registry
        self.max_tool_result_chars = validate_max_tool_result_chars(
            max_tool_result_chars
        )
        self.max_tool_argument_chars = validate_max_tool_argument_chars(
            max_tool_argument_chars
        )
        # Optional process-wide counters; standalone services
        # simply do not record decisions.
        self.metrics = metrics

    def _bound_result(self, tool_name: str, result: str) -> str:
        """Truncate before any record persists the result.

        The approval record, the idempotency operation record, the
        task steps/output, and the assistant message all derive from
        this one bounded string, so they stay identical.
        """
        bounded = truncate_text(
            result, self.max_tool_result_chars, label="tool result"
        )
        if len(bounded) != len(result):
            log_text_truncated(
                logger,
                event="agent.tool_result.truncated",
                request_id=None,
                original_chars=len(result),
                limit=self.max_tool_result_chars,
                tool=tool_name,
            )
        return bounded

    async def approve(
        self,
        approval_id: str,
        *,
        decided_by: str = ANONYMOUS_PRINCIPAL,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        # decided_by is the audit principal (token fingerprint when
        # API authentication is enabled, "anonymous" otherwise); it
        # is recorded at claim time so it survives execution crashes.
        approval, claimed = self.repository.claim_approval(
            approval_id,
            decided_by=decided_by,
        )
        if approval is None:
            raise ApprovalNotFoundError(approval_id)

        # Bind the parked task's id for execution and decision
        # logging: request_id stays the decision request's id,
        # task_id links back to the run that parked the call.
        # Binding starts after the claim so no pre-read can
        # lazy-expire the approval ahead of the claim's own
        # expiry/decided_by handling.
        with bind_task_id(approval.task_id):
            return await self._approve_after_claim(
                approval,
                claimed,
                approval_id=approval_id,
                decided_by=decided_by,
            )

    async def _approve_after_claim(
        self,
        approval: ToolApprovalRecord,
        claimed: bool,
        *,
        approval_id: str,
        decided_by: str,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        if not claimed:
            if approval.status == "pending":
                approval = (
                    self.repository.fail_stale_approval(
                        approval_id,
                        error_code="TOOL_APPROVAL_STALE",
                        error_message=(
                            "task is no longer awaiting approval"
                        ),
                        decided_by=decided_by,
                    )
                    or approval
                )
            if approval.status in {"approved", "failed"}:
                # A previous approve may have recorded the decision but
                # failed while finalizing the task.  Reconcile from the
                # recorded result/error without re-executing the tool.
                approval, task, _changed = (
                    self.repository.finalize_approval_task(
                        approval_id,
                        max_argument_chars=self.max_tool_argument_chars,
                    )
                )
                assert approval is not None
                return approval, task
            if approval.status == "executing":
                # A previous approve may have finished the idempotency
                # operation but crashed before finishing the approval.
                # Repair from the recorded operation outcome instead of
                # leaving the task awaiting a decision that already
                # happened; an in-progress operation is left alone.
                approval, task, _changed = (
                    self.repository.repair_executing_approval_from_operation(
                        approval_id,
                        max_argument_chars=self.max_tool_argument_chars,
                    )
                )
                assert approval is not None
                return approval, task
            return approval, self.repository.get_task(approval.task_id)

        # This call won the decision transition, so the approval
        # counts exactly once here; idempotent repeats take the
        # not-claimed path above and never double-count, even if
        # execution or finalization later fails or is cancelled.
        if self.metrics is not None:
            self.metrics.record_approval("approved")
        started = perf_counter()
        status = "approved"
        result: str | None = None
        error_code: str | None = None
        error_message: str | None = None
        operation_key: str | None = None
        exception_type: str | None = None
        try:
            spec = self.registry.get(approval.tool_name)
            if spec.side_effect:
                # Key on the validated values (defaults filled,
                # validators applied) so arguments that execute
                # identically deduplicate even when the model
                # serialized them differently.  Invalid arguments
                # fall back to the raw dict; execution then fails
                # validation and the failure is recorded as before.
                try:
                    arguments_json = _canonical_arguments(
                        spec.validated_values(approval.arguments)
                    )
                except (ToolArgumentsError, TypeError, ValueError):
                    arguments_json = _canonical_arguments(approval.arguments)
                operation_key = _operation_key(
                    approval.tool_name,
                    arguments_json,
                )
                # The operation key hashes the complete canonical
                # arguments, but the stored copy is bounded: a
                # legacy oversized approval still executes its
                # exact arguments while its idempotency record
                # keeps only a summary marker.
                stored_arguments = arguments_json
                if len(arguments_json) > self.max_tool_argument_chars:
                    summary, _original = summarize_arguments(
                        approval.arguments,
                        self.max_tool_argument_chars,
                    )
                    stored_arguments = serialize_arguments(summary)
                result, error_code, error_message = await self._execute_once(
                    approval,
                    operation_key=operation_key,
                    arguments_json=stored_arguments,
                )
                if error_code is not None:
                    status = "failed"
            else:
                result = self._bound_result(
                    approval.tool_name,
                    await self.registry.execute_async(
                        approval.tool_name,
                        approval.arguments,
                    ),
                )
        except asyncio.CancelledError:
            self._cancel_quietly(approval, operation_key)
            raise
        except Exception as exc:
            # Type only: the message may embed argument values.
            exception_type = type(exc).__name__
            status = "failed"
            error_code, error_message = _execution_failure(exc)

        # One transaction: the approval decision and the task
        # finalization (assistant message, task transition,
        # conversation timestamp) land together or not at all.  If
        # this fails after the idempotency operation was finished,
        # a retry repairs the executing approval from that recorded
        # operation outcome without re-executing the tool.
        duration_ms = round((perf_counter() - started) * 1000, 3)
        approval, task, _changed = (
            self.repository.finish_approval_and_finalize(
                approval_id,
                status=status,
                result=result,
                error_code=error_code,
                error_message=error_message,
                duration_ms=duration_ms,
                max_argument_chars=self.max_tool_argument_chars,
                decided_by=decided_by,
            )
        )
        assert approval is not None
        # Exactly one decision log per claimed approve, after
        # the decision transaction lands; idempotent repeats
        # take the not-claimed path and do not re-log.  The
        # argument count is logged, never the arguments or the
        # decided_by principal.
        log_event(
            logger,
            logging.INFO if status == "approved" else logging.WARNING,
            "approval.decided",
            approval_id=approval.id,
            task_id=approval.task_id,
            conversation_id=approval.conversation_id,
            decision="approve",
            tool=approval.tool_name,
            status=approval.status,
            error_code=error_code,
            exception_type=exception_type,
            duration_ms=duration_ms,
            argument_count=len(approval.arguments),
        )
        return approval, task

    async def _execute_once(
        self,
        approval: ToolApprovalRecord,
        *,
        operation_key: str,
        arguments_json: str,
    ) -> tuple[str | None, str | None, str | None]:
        record, claimed = self.repository.claim_tool_operation(
            operation_key,
            approval.tool_name,
            arguments_json,
            approval_id=approval.id,
        )
        if not claimed:
            if record.status == "completed":
                return record.result, None, None
            if record.status == "failed":
                return (
                    None,
                    record.error_code or "TOOL_EXECUTION_FAILED",
                    record.error_message or "side effect previously failed",
                )
            return (
                None,
                "TOOL_OPERATION_IN_PROGRESS",
                "an identical side effect is already in progress",
            )

        try:
            result = self._bound_result(
                approval.tool_name,
                await self.registry.execute_async(
                    approval.tool_name,
                    approval.arguments,
                ),
            )
        except Exception as exc:
            if isinstance(exc, ToolTimeoutError):
                error_code, error_message = _unknown_outcome_failure()
            else:
                error_code, error_message = _execution_failure(exc)
            log_event(
                logger,
                logging.WARNING,
                "approval.tool.failed",
                approval_id=approval.id,
                task_id=approval.task_id,
                tool=approval.tool_name,
                error_code=error_code,
                exception_type=type(exc).__name__,
                argument_count=len(approval.arguments),
            )
            self.repository.finish_tool_operation(
                operation_key,
                status="failed",
                error_code=error_code,
                error_message=error_message,
            )
            return None, error_code, error_message

        self.repository.finish_tool_operation(
            operation_key,
            status="completed",
            result=result,
        )
        return result, None, None

    def _cancel_quietly(
        self,
        approval: ToolApprovalRecord,
        operation_key: str | None,
    ) -> None:
        # The request outcome is known (the client went away), but a
        # claimed side effect may still land from its worker thread,
        # so its operation record gets the unknown-outcome failure.
        operation_error_code, operation_error_message = (
            _unknown_outcome_failure()
            if operation_key is not None
            else (None, None)
        )
        # A shutdown cancellation is not a client disconnect;
        # record which one actually ended the execution.
        if is_shutdown_cancelled():
            error_code = "SERVICE_SHUTTING_DOWN"
            error_message = "Service shut down before completion"
        else:
            error_code = "CLIENT_DISCONNECTED"
            error_message = "Client disconnected before completion"
        try:
            self.repository.cancel_approval_execution(
                approval.id,
                operation_key=operation_key,
                error_code=error_code,
                error_message=error_message,
                operation_error_code=operation_error_code,
                operation_error_message=operation_error_message,
            )
        except PersistenceError:
            log_event(
                logger,
                logging.ERROR,
                "persistence.failed",
                operation="cancel_approval_execution",
                approval_id=approval.id,
                task_id=approval.task_id,
                tool=approval.tool_name,
                error_code=error_code,
            )
            return
        log_event(
            logger,
            logging.INFO,
            "approval.execution.cancelled",
            approval_id=approval.id,
            task_id=approval.task_id,
            tool=approval.tool_name,
            argument_count=len(approval.arguments),
        )

    def reject(
        self,
        approval_id: str,
        *,
        decided_by: str = ANONYMOUS_PRINCIPAL,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        approval, task, _changed = self.repository.reject_approval(
            approval_id,
            error_code="TOOL_APPROVAL_REJECTED",
            error_message="User rejected the pending tool action",
            stale_error_code="TOOL_APPROVAL_STALE",
            stale_error_message="task is no longer awaiting approval",
            decided_by=decided_by,
        )
        if approval is None:
            raise ApprovalNotFoundError(approval_id)
        # Only the call that actually transitioned the approval
        # counts; repeats and stale-approval failures do not.
        if (
            self.metrics is not None
            and _changed
            and approval.status == "rejected"
        ):
            self.metrics.record_approval("rejected")
        if _changed:
            # One decision log per transitioned reject (a stale
            # approval transitioned to failed included), with
            # the argument count but never the arguments or the
            # decided_by principal.
            log_event(
                logger,
                logging.INFO,
                "approval.decided",
                approval_id=approval.id,
                task_id=approval.task_id,
                conversation_id=approval.conversation_id,
                decision="reject",
                tool=approval.tool_name,
                status=approval.status,
                error_code=approval.error_code,
                argument_count=len(approval.arguments),
            )
        return approval, task
