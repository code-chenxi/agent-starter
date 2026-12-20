"""In-process runtime metrics behind ``GET /metrics``.

The registry holds only bounded, aggregate state: scalar
counters, a status-code map (status codes are validated to the
100-599 range, so at most 500 keys can ever exist), and a
latency sum/count pair from which the average is derived in
O(1).  There are deliberately no per-request, per-client,
per-path, or per-tool series: labels derived from caller input
would grow memory without bound and could leak request
parameters, tool arguments, tokens, or client addresses into
the snapshot.  Nothing recorded here identifies a caller or a
payload; the snapshot is counts and one average only.

Boundary: counters live in this process's memory.  They reset
to zero on restart and are not shared across workers or
replicas, so each process reports only its own traffic; a
deployment that needs fleet-wide numbers should aggregate the
per-process snapshots (or the structured logs) externally.
"""

from __future__ import annotations

import math
import threading
from time import perf_counter
from typing import Literal

from starlette.types import ASGIApp, Message, Receive, Scope, Send

AgentRunOutcome = Literal["succeeded", "failed", "awaiting_approval"]
ApprovalEvent = Literal["created", "approved", "rejected"]

_OUTCOMES = frozenset({"succeeded", "failed", "awaiting_approval"})
_APPROVAL_EVENTS = frozenset({"created", "approved", "rejected"})


def _validate_count(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


class MetricsRegistry:
    """Thread-safe aggregate counters for one process.

    Every record method is O(1) and stores no caller-derived
    labels, so memory stays bounded no matter how much traffic
    the process serves.  A lock guards each update because sync
    endpoints run in a thread pool while async endpoints run on
    the event loop.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests_total = 0
        self._requests_by_status: dict[int, int] = {}
        self._latency_total_ms = 0.0
        self._agent_runs_total = 0
        self._agent_runs_succeeded = 0
        self._agent_runs_failed = 0
        self._agent_runs_awaiting_approval = 0
        self._model_calls_total = 0
        self._tool_calls_total = 0
        self._approvals_created = 0
        self._approvals_approved = 0
        self._approvals_rejected = 0

    def record_request(self, status_code: int, duration_ms: float) -> None:
        """Count one HTTP response and its latency.

        The status code is the only label, and it is validated
        to the HTTP range so the by-status map cannot grow past
        500 entries.  Latency is folded into a running sum; no
        per-request sample is retained.
        """
        if (
            isinstance(status_code, bool)
            or not isinstance(status_code, int)
            or not 100 <= status_code <= 599
        ):
            raise ValueError(
                "status_code must be an integer between 100 and 599"
            )
        if (
            isinstance(duration_ms, bool)
            or not isinstance(duration_ms, (int, float))
            or not math.isfinite(duration_ms)
            or duration_ms < 0
        ):
            raise ValueError(
                "duration_ms must be a finite number "
                "greater than or equal to zero"
            )
        with self._lock:
            self._requests_total += 1
            self._requests_by_status[status_code] = (
                self._requests_by_status.get(status_code, 0) + 1
            )
            self._latency_total_ms += float(duration_ms)

    def record_agent_run(
        self,
        outcome: AgentRunOutcome,
        *,
        model_calls: int = 0,
        tool_calls: int = 0,
    ) -> None:
        """Count one finished (or approval-parked) agent turn.

        ``model_calls`` and ``tool_calls`` are the counts recorded
        on the run result: logical model calls for the turn and
        recorded tool-call steps.  Only the numbers are kept,
        never tool names or arguments.
        """
        if outcome not in _OUTCOMES:
            raise ValueError(f"unknown agent run outcome: {outcome!r}")
        model_calls = _validate_count("model_calls", model_calls)
        tool_calls = _validate_count("tool_calls", tool_calls)
        with self._lock:
            self._agent_runs_total += 1
            if outcome == "succeeded":
                self._agent_runs_succeeded += 1
            elif outcome == "failed":
                self._agent_runs_failed += 1
            else:
                self._agent_runs_awaiting_approval += 1
            self._model_calls_total += model_calls
            self._tool_calls_total += tool_calls

    def record_approval(self, event: ApprovalEvent) -> None:
        """Count one approval creation or decision."""
        if event not in _APPROVAL_EVENTS:
            raise ValueError(f"unknown approval event: {event!r}")
        with self._lock:
            if event == "created":
                self._approvals_created += 1
            elif event == "approved":
                self._approvals_approved += 1
            else:
                self._approvals_rejected += 1

    def snapshot(self) -> dict:
        """Return a detached copy of the current counters.

        The average latency covers exactly the counted requests
        (``requests.total``); it is ``0.0`` before the first one.
        Mutating the returned dict cannot affect the registry.
        """
        with self._lock:
            total = self._requests_total
            average_latency_ms = (
                round(self._latency_total_ms / total, 3) if total else 0.0
            )
            return {
                "requests": {
                    "total": total,
                    "by_status": {
                        str(status): self._requests_by_status[status]
                        for status in sorted(self._requests_by_status)
                    },
                    "average_latency_ms": average_latency_ms,
                },
                "agent_runs": {
                    "total": self._agent_runs_total,
                    "succeeded": self._agent_runs_succeeded,
                    "failed": self._agent_runs_failed,
                    "awaiting_approval": (
                        self._agent_runs_awaiting_approval
                    ),
                },
                "model_calls": {"total": self._model_calls_total},
                "tool_calls": {"total": self._tool_calls_total},
                "approvals": {
                    "created": self._approvals_created,
                    "approved": self._approvals_approved,
                    "rejected": self._approvals_rejected,
                },
            }


class MetricsMiddleware:
    """Pure ASGI middleware counting every HTTP response.

    Installed outermost (after the auth gate and CORS), so
    ``401``/``429`` rejections and CORS preflights are counted
    alongside routed responses, and ``/health`` is counted
    like any other path.  Latency
    runs from middleware entry until the inner application
    returns, which for streaming responses is when the stream
    finishes or the client disconnects.  A request that never
    produces a response (disconnect while the body is read) has
    no status to count and is not recorded, keeping
    ``requests.total`` equal to the sum of ``by_status``.  The
    in-flight ``GET /metrics`` request is therefore absent from
    its own snapshot and present in the next one.

    Only the status code and duration are recorded: no path,
    method, headers, client address, or body ever reaches the
    registry.
    """

    def __init__(self, app: ASGIApp, *, registry: MetricsRegistry) -> None:
        self.app = app
        self.registry = registry

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = perf_counter()
        status_code: int | None = None

        async def send_capturing_status(message: Message) -> None:
            nonlocal status_code
            if (
                message["type"] == "http.response.start"
                and status_code is None
            ):
                status = message.get("status")
                if isinstance(status, int) and not isinstance(
                    status, bool
                ):
                    status_code = status
            await send(message)

        try:
            await self.app(scope, receive, send_capturing_status)
        finally:
            if status_code is not None and 100 <= status_code <= 599:
                self.registry.record_request(
                    status_code,
                    (perf_counter() - started) * 1000,
                )
