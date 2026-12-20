"""Disconnect-aware SSE adapter around the Agent event stream."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from typing import Protocol

from app.agent.models import AgentEvent
from app.api.sse import format_sse
from app.core.errors import CONVERSATION_BUSY
from app.observability.logging import log_event
from app.persistence import ConversationBusyError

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

    async def produce() -> None:
        try:
            async for event in event_stream:
                await queue.put(event)
        except asyncio.CancelledError:
            raise
        except ConversationBusyError:
            # Prepare found an active task in this conversation
            # (another process, or a parked approval).  The
            # response has already begun, so this is the SSE
            # counterpart of the non-streaming 409: same code and
            # message, and nothing was persisted for this turn.
            await queue.put(
                AgentEvent(
                    type="error",
                    data={
                        "error": {
                            **CONVERSATION_BUSY.to_detail(),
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
                        "reason": "conversation_busy",
                    },
                )
            )
        except Exception:
            logger.exception(
                "Unhandled streaming failure: request_id=%s",
                request_id,
            )
            await queue.put(
                AgentEvent(
                    type="error",
                    data={
                        "error": {
                            "code": "INTERNAL_ERROR",
                            "message": "流式执行失败",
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
                        "reason": "internal_error",
                    },
                )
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
