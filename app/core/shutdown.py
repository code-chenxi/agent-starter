"""Graceful-shutdown tracking for in-flight agent work.

The ASGI lifespan shutdown hook can fire while requests are
still running (a server draining connections, a test client
exiting its context, an orchestrator sending SIGTERM).  Without
tracking, shutdown closed the repository underneath a running
turn and never closed the model client or MCP subprocesses at
all.

:class:`InFlightTracker` is the rendezvous: endpoints that run
agent work (a sync turn, a streaming turn, an approval
execution, a knowledge query) register their task with
:meth:`InFlightTracker.track`; lifespan shutdown calls
:meth:`InFlightTracker.drain`, which

1. latches ``shutting_down`` so new tracked work is refused
   with :class:`ServiceShuttingDownError` instead of starting
   against resources that are about to close,
2. waits up to the configured grace period for in-flight tasks
   to finish on their own, and
3. cancels whatever remains and waits a bounded time for the
   cancellations to settle, so a task that ignores cancellation
   cannot hang shutdown forever (it is reported as abandoned
   and resource closing proceeds).

Tasks cancelled by drain are marked, so the execution layer can
terminalize them as ``SERVICE_SHUTTING_DOWN`` rather than
mislabeling them as client disconnects.  All state is touched
only from the event loop serving the app, so no lock is needed.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from app.observability.logging import log_event

logger = logging.getLogger(__name__)

# How long drain waits for cancelled tasks to actually unwind
# before giving up on them.  Cancellation of a model/tool await
# settles in milliseconds; this bound only bites for work that
# suppresses CancelledError, which must not hang shutdown.
CANCEL_SETTLE_SECONDS = 5.0

# Tasks drain has cancelled for shutdown.  A WeakSet would drop
# the mark if the task object were collected before its
# cancellation handler ran; a plain set keyed by id(task) is
# exact.  Entries are removed by a done callback when the task
# actually finishes -- not when the tracked section exits,
# because cancellation keeps unwinding through outer handlers
# (e.g. the SSE adapter around a tracked stream) that still
# need to tell a shutdown cancellation from a disconnect, and
# the id cannot be reused while the task object is alive.
_shutdown_cancelled: set[int] = set()


def is_shutdown_cancelled(task: asyncio.Task | None = None) -> bool:
    """Whether ``task`` (default: current) was cancelled by drain."""
    if task is None:
        try:
            task = asyncio.current_task()
        except RuntimeError:
            return False
    return task is not None and id(task) in _shutdown_cancelled


class ServiceShuttingDownError(Exception):
    """New agent work was refused because shutdown has begun."""

    code = "SERVICE_SHUTTING_DOWN"


@dataclass(frozen=True, slots=True)
class DrainOutcome:
    """What drain found and did, for logging and tests."""

    in_flight: int
    cancelled: int
    abandoned: int


class InFlightTracker:
    """Track tasks running agent work; drain them on shutdown."""

    def __init__(self) -> None:
        # Reference count per task: one task may nest tracked
        # sections, and it must stay tracked until the outermost
        # section exits.
        self._counts: dict[asyncio.Task, int] = {}
        self._shutting_down = False

    @property
    def shutting_down(self) -> bool:
        return self._shutting_down

    @property
    def in_flight(self) -> int:
        return sum(1 for task in self._counts if not task.done())

    @asynccontextmanager
    async def track(self) -> AsyncIterator[None]:
        """Register the current task as running agent work.

        Raises :class:`ServiceShuttingDownError` once shutdown
        has begun, so no new turn starts against closing
        resources.  The check and the registration are
        synchronous, so drain can never miss a task that passed
        the check.
        """
        if self._shutting_down:
            raise ServiceShuttingDownError(
                "service is shutting down; retry after restart"
            )
        task = asyncio.current_task()
        if task is None:  # pragma: no cover - track() is async
            yield
            return
        self._counts[task] = self._counts.get(task, 0) + 1
        try:
            yield
        finally:
            remaining = self._counts.get(task, 1) - 1
            if remaining > 0:
                self._counts[task] = remaining
            else:
                self._counts.pop(task, None)
                if id(task) in _shutdown_cancelled:
                    task.add_done_callback(
                        lambda done: _shutdown_cancelled.discard(
                            id(done)
                        )
                    )

    async def drain(
        self,
        timeout_seconds: float,
        *,
        cancel_settle_seconds: float = CANCEL_SETTLE_SECONDS,
    ) -> DrainOutcome:
        """Refuse new work, wait for in-flight work, then cancel.

        ``timeout_seconds`` is the grace period (0 cancels
        immediately).  Returns counts only; the caller closes
        resources afterwards, in its own order.
        """
        self._shutting_down = True
        current = asyncio.current_task()
        pending = {
            task
            for task in self._counts
            if not task.done() and task is not current
        }
        in_flight = len(pending)
        log_event(
            logger,
            logging.INFO,
            "shutdown.started",
            in_flight=in_flight,
            timeout_seconds=timeout_seconds,
        )
        if pending and timeout_seconds > 0:
            _done, pending = await asyncio.wait(
                pending, timeout=timeout_seconds
            )
            pending = {task for task in pending if not task.done()}
        cancelled = 0
        abandoned = 0
        if pending:
            cancelled = len(pending)
            log_event(
                logger,
                logging.WARNING,
                "shutdown.cancelling",
                in_flight=cancelled,
                timeout_seconds=timeout_seconds,
            )
            for task in pending:
                # Mark before cancelling so the task's own
                # cancellation handler can tell a shutdown
                # cancellation from a client disconnect.
                _shutdown_cancelled.add(id(task))
                task.cancel()
            if cancel_settle_seconds > 0:
                _done, still = await asyncio.wait(
                    pending, timeout=cancel_settle_seconds
                )
            else:
                still = {task for task in pending if not task.done()}
            abandoned = len(
                {task for task in still if not task.done()}
            )
            if abandoned:
                # Work that suppresses cancellation (or is stuck
                # in a worker thread) must not hang shutdown;
                # resource closing proceeds and the abandoned
                # count is the operator's signal.
                log_event(
                    logger,
                    logging.WARNING,
                    "shutdown.abandoned",
                    in_flight=abandoned,
                )
        outcome = DrainOutcome(
            in_flight=in_flight,
            cancelled=cancelled,
            abandoned=abandoned,
        )
        log_event(
            logger,
            logging.INFO,
            "shutdown.drained",
            in_flight=outcome.in_flight,
            cancelled=outcome.cancelled,
            abandoned=outcome.abandoned,
        )
        return outcome
