"""Disconnect-aware SSE adapter around the Agent event stream."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from typing import Protocol

from app.agent.execution import ConversationNotFoundError
from app.agent.models import AgentEvent
from app.api.sse import format_sse
from app.core.errors import (
    CONVERSATION_BUSY,
    CONVERSATION_NOT_FOUND,
    PERSISTENCE_UNAVAILABLE,
    SERVICE_SHUTTING_DOWN,
)
from app.core.shutdown import (
    ServiceShuttingDownError,
    is_shutdown_cancelled,
)
from app.observability.logging import log_event
from app.persistence import ConversationBusyError, PersistenceError

logger = logging.getLogger(__name__)


class DisconnectAwareRequest(Protocol):
    async def is_disconnected(self) -> bool: ...


async def stream_with_disconnect(
    event_stream: AsyncIterator[AgentEvent],
    request: DisconnectAwareRequest,
    *,
    request_id: str,
    poll_interval: float = 0.05,
) -> AsyncIterator[str]:
    queue: asyncio.Queue[AgentEvent | None] = asyncio.Queue()

    async def emit_error(code: str, message: str, reason: str) -> None:
        await queue.put(
            AgentEvent(
                type="error",
                data={
                    "error": {
                        "code": code,
                        "message": message,
                        "request_id": request_id,
                    },
                },
            )
        )
        await queue.put(
            AgentEvent(
                type="done",
                data={
                    "ok": False,
                    "request_id": request_id,
                    "reason": reason,
                },
            )
        )

    async def produce() -> None:
        try:
            async for event in event_stream:
                await queue.put(event)
        except asyncio.CancelledError:
            if is_shutdown_cancelled():
                # Drain cancelled this producer past the grace
                # period.  The response has already begun, so
                # end it with the same terminal pair as the
                # refusal race below instead of a bare EOF the
                # client cannot tell from a truncated
                # connection.  The queue is unbounded, so these
                # puts never suspend and are safe to await from
                # a cancelled task; the consumer drains them
                # before the None sentinel.  A client-disconnect
                # cancellation is unmarked and fabricates
                # nothing for a vanished client.
                await emit_error(
                    SERVICE_SHUTTING_DOWN.code,
                    SERVICE_SHUTTING_DOWN.message,
                    "service_shutting_down",
                )
            raise
        except ConversationNotFoundError:
            # The conversation was deleted between the endpoint's
            # existence pre-check and prepare inside the turn
            # lock.  The response has already begun, so this is
            # the SSE counterpart of the non-streaming 404: same
            # code and message, nothing persisted for this turn.
            await emit_error(
                CONVERSATION_NOT_FOUND.code,
                CONVERSATION_NOT_FOUND.message,
                "conversation_not_found",
            )
        except ServiceShuttingDownError:
            # Shutdown began between the endpoint's pre-check
            # and the stream starting; nothing was persisted
            # for this turn.  Same code as the non-streaming
            # 503 envelope.
            await emit_error(
                SERVICE_SHUTTING_DOWN.code,
                SERVICE_SHUTTING_DOWN.message,
                "service_shutting_down",
            )
        except ConversationBusyError:
            # Prepare found an active task in this conversation
            # (another process, or a parked approval).  The
            # response has already begun, so this is the SSE
            # counterpart of the non-streaming 409: same code and
            # message, and nothing was persisted for this turn.
            await emit_error(
                CONVERSATION_BUSY.code,
                CONVERSATION_BUSY.message,
                "conversation_busy",
            )
        except PersistenceError as exc:
            # Storage failed at prepare, completion, or approval
            # parking.  Classify exactly as the non-streaming 503
            # envelope (same code and message) so clients can tell
            # a transient storage outage from an internal bug;
            # internal storage detail stays in the server log and
            # is never echoed into the SSE payload.
            log_event(
                logger,
                logging.ERROR,
                "persistence.failed",
                request_id=request_id,
                operation="agent_stream",
                exception_type=type(exc).__name__,
            )
            await emit_error(
                PERSISTENCE_UNAVAILABLE.code,
                PERSISTENCE_UNAVAILABLE.message,
                "persistence_error",
            )
        except Exception as exc:
            # Type only: an unhandled failure's message may
            # embed tool argument or model content.
            log_event(
                logger,
                logging.ERROR,
                "agent.stream.failed",
                request_id=request_id,
                exception_type=type(exc).__name__,
            )
            await emit_error(
                "INTERNAL_ERROR",
                "流式执行失败",
                "internal_error",
            )
        finally:
            await queue.put(None)

    producer = asyncio.create_task(produce())
    try:
        while True:
            if await request.is_disconnected():
                producer.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await producer
                log_event(
                    logger,
                    logging.INFO,
                    "agent.stream.disconnected",
                    request_id=request_id,
                )
                return

            try:
                event = await asyncio.wait_for(
                    queue.get(),
                    timeout=poll_interval,
                )
            except TimeoutError:
                continue
            if event is None:
                return
            yield format_sse(event)
    finally:
        if not producer.done():
            producer.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await producer
