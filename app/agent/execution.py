"""Persist Agent execution around the pure AgentService."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from app.agent.models import AgentEvent, AgentRunResult
from app.agent.runtime import AgentModelCallError
from app.agent.service import AgentService
from app.core.errors import ErrorSpec, model_error_spec
from app.models.base import ModelClientError
from app.observability.logging import log_event
from app.persistence import PersistenceError, SQLiteRepository

logger = logging.getLogger(__name__)


class ConversationNotFoundError(Exception):
    pass


@dataclass(slots=True)
class ExecutionContext:
    conversation_id: str
    task_id: str
    approval_id: str | None = None


class ConversationTurnLocks:
    """One FIFO lock per conversation, created on demand.

    A turn spans prepare (user message persisted), model/tool
    execution, and completion (assistant message persisted).
    Without serialization, two concurrent turns on one
    conversation persist both user messages first and then
    complete in model-latency order, so the stored history no
    longer pairs each answer with its question.  Holding the
    conversation's lock for the whole turn keeps user/assistant
    pairs in request order; different conversations use
    different locks and stay parallel.

    Entries are reference-counted (holder plus waiters) and
    dropped when the count reaches zero, so the registry does
    not grow with every conversation ever seen.  Counting is
    synchronous between awaits on a single event loop, so no
    extra guard lock is needed.  This serializes turns within
    one process; across processes the repository's prepare-time
    active-task guard (``ConversationBusyError``) is what keeps
    two turns from interleaving, and its state-machine
    transitions remain the guard for approval decisions
    themselves.  A queued turn behind one that parks in
    ``awaiting_approval`` therefore gets the busy conflict from
    prepare instead of running ahead of the approval outcome.
    """

    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = {}
        self._references: dict[str, int] = {}

    @asynccontextmanager
    async def hold(
        self,
        conversation_id: str | None,
    ) -> AsyncIterator[None]:
        if conversation_id is None:
            # A request without a conversation creates a brand
            # new one in prepare; it cannot contend with anyone.
            yield
            return
        lock = self._locks.get(conversation_id)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[conversation_id] = lock
            self._references[conversation_id] = 0
        self._references[conversation_id] += 1
        try:
            # Cancellation while queued lands here before
            # anything was prepared or persisted; the finally
            # below only drops this waiter's reference.
            async with lock:
                yield
        finally:
            self._references[conversation_id] -= 1
            if self._references[conversation_id] == 0:
                del self._references[conversation_id]
                del self._locks[conversation_id]


class AgentExecutionStore:
    def __init__(
        self,
        service: AgentService,
        repository: SQLiteRepository,
        *,
        turn_locks: ConversationTurnLocks | None = None,
    ) -> None:
        self.service = service
        self.repository = repository
        # The API layer passes one registry shared by every
        # request (and by approval execution); a standalone
        # store serializes its own turns with a private one.
        self.turn_locks = turn_locks or ConversationTurnLocks()

    def prepare(
        self,
        text: str,
        request_id: str,
        conversation_id: str | None = None,
    ) -> ExecutionContext:
        # Single transaction: conversation (when new), running task,
        # and user message land together or not at all, so a
        # persistence failure cannot leave an orphan running task.
        prepared = self.repository.prepare_execution(
            text,
            request_id,
            conversation_id,
        )
        if prepared is None:
            raise ConversationNotFoundError(conversation_id)
        conversation, task = prepared
        return ExecutionContext(
            conversation_id=conversation.id,
            task_id=task.id,
        )

    async def run_turn(
        self,
        text: str,
        request_id: str,
        conversation_id: str | None = None,
    ) -> tuple[ExecutionContext, AgentRunResult]:
        """Prepare and run one turn under the conversation lock.

        Prepare is inside the lock: a queued turn's user message
        is persisted only when its turn starts, after the
        previous turn's assistant message.
        """
        async with self.turn_locks.hold(conversation_id):
            context = self.prepare(text, request_id, conversation_id)
            result = await self.run(context, text, request_id)
            return context, result

    async def stream_turn(
        self,
        text: str,
        request_id: str,
        conversation_id: str | None = None,
    ) -> AsyncIterator[AgentEvent]:
        """Stream one turn under the conversation lock.

        The lock is acquired when iteration starts, not when
        this generator is created, so a stream that is never
        consumed (or is cancelled while queued) persists
        nothing and holds nothing.  The lock is released when
        the stream finishes, fails, or is closed/disconnected.
        """
        async with self.turn_locks.hold(conversation_id):
            context = self.prepare(text, request_id, conversation_id)
            async for event in self.stream(context, text, request_id):
                yield event

    async def run(
        self,
        context: ExecutionContext,
        text: str,
        request_id: str,
    ) -> AgentRunResult:
        try:
            result = await self.service.run_for_execution(
                text,
                request_id=request_id,
            )
        except AgentModelCallError as exc:
            error = model_error_spec(exc.error)
            self.repository.fail_task(
                context.task_id,
                error_code=error.code,
                error_message=error.message,
                steps=[
                    step.model_dump(mode="json")
                    for step in exc.result.steps
                ],
                usage=exc.result.usage.model_dump(),
                model_calls=exc.result.model_calls,
            )
            raise exc.error from exc
        except asyncio.CancelledError:
            self._fail_quietly(
                context.task_id,
                "CLIENT_DISCONNECTED",
                "Client disconnected before completion",
            )
            raise
        except ModelClientError as exc:
            error = model_error_spec(exc)
            self.repository.fail_task(
                context.task_id,
                error_code=error.code,
                error_message=error.message,
            )
            raise
        except Exception:
            self._fail_quietly(
                context.task_id,
                "INTERNAL_ERROR",
                "Agent execution failed",
            )
            raise

        if result.stopped_reason == "approval_required":
            approval_step = next(
                step
                for step in result.steps
                if step.status == "pending_approval"
            )
            approval = self.repository.create_approval_for_task(
                context.task_id,
                context.conversation_id,
                tool_call_id=approval_step.tool_call_id,
                tool_name=approval_step.tool,
                arguments=approval_step.arguments,
                steps=[step.model_dump(mode="json") for step in result.steps],
                usage=result.usage.model_dump(),
                model_calls=result.model_calls,
            )
            context.approval_id = approval.id
            return result

        error = self.service.error_for(result)
        if error is not None:
            self.repository.fail_task(
                context.task_id,
                error_code=error.code,
                error_message=error.message,
                steps=[step.model_dump(mode="json") for step in result.steps],
                usage=result.usage.model_dump(),
                model_calls=result.model_calls,
            )
            return result

        # Single transaction: the assistant message and the task
        # completion land together or not at all, so a persistence
        # failure cannot leave a visible answer on a running task
        # or duplicate the message on retry.
        self.repository.complete_task_with_message(
            context.task_id,
            context.conversation_id,
            output_text=result.content or "",
            steps=[step.model_dump(mode="json") for step in result.steps],
            usage=result.usage.model_dump(),
            model_calls=result.model_calls,
        )
        return result

    async def stream(
        self,
        context: ExecutionContext,
        text: str,
        request_id: str,
    ) -> AsyncIterator[AgentEvent]:
        steps: list[dict] = []
        error: ErrorSpec | None = None
        # Set once a terminal ``done`` event has been persisted
        # (completed, failed, or parked in ``awaiting_approval``).
        # Closing the generator after that point is a normal
        # end-of-stream, not a disconnect.
        finished = False
        try:
            async for event in self.service.stream(text, request_id=request_id):
                if event.type == "tool_result":
                    steps.append(event.data.get("step", {}))
                elif event.type == "error":
                    detail = event.data.get("error", {})
                    error = ErrorSpec(
                        status_code=500,
                        code=str(detail.get("code", "INTERNAL_ERROR")),
                        message=str(detail.get("message", "流式执行失败")),
                    )
                elif event.type == "done":
                    if event.data.get("ok"):
                        result = AgentRunResult.model_validate(
                            event.data["result"]
                        )
                        if result.stopped_reason == "approval_required":
                            approval_step = next(
                                step
                                for step in result.steps
                                if step.status == "pending_approval"
                            )
                            approval = self.repository.create_approval_for_task(
                                context.task_id,
                                context.conversation_id,
                                tool_call_id=approval_step.tool_call_id,
                                tool_name=approval_step.tool,
                                arguments=approval_step.arguments,
                                steps=[
                                    step.model_dump(mode="json")
                                    for step in result.steps
                                ],
                                usage=result.usage.model_dump(),
                                model_calls=result.model_calls,
                            )
                            context.approval_id = approval.id
                            event.data["approval_id"] = approval.id
                            event.data["status"] = "approval_required"
                        else:
                            # Single transaction, as in run(): the
                            # assistant message and the completion
                            # land together or not at all.
                            self.repository.complete_task_with_message(
                                context.task_id,
                                context.conversation_id,
                                output_text=result.content or "",
                                steps=[
                                    step.model_dump(mode="json")
                                    for step in result.steps
                                ],
                                usage=result.usage.model_dump(),
                                model_calls=result.model_calls,
                            )
                    else:
                        result_data = event.data.get("result")
                        result = (
                            AgentRunResult.model_validate(result_data)
                            if result_data
                            else None
                        )
                        self.repository.fail_task(
                            context.task_id,
                            error_code=error.code if error else "INTERNAL_ERROR",
                            error_message=(
                                error.message if error else "Agent execution failed"
                            ),
                            steps=(
                                [step.model_dump(mode="json") for step in result.steps]
                                if result
                                else steps
                            ),
                            usage=result.usage.model_dump() if result else {},
                            model_calls=result.model_calls if result else 0,
                        )
                    event.data["conversation_id"] = context.conversation_id
                    event.data["task_id"] = context.task_id
                    finished = True
                yield event
        except GeneratorExit:
            # The consumer closed the generator directly (aclose())
            # instead of cancelling the consuming task, so no
            # CancelledError arrives.  Persist the same disconnect
            # outcome unless the task already reached a terminal or
            # approval-parked state.  Nothing may be yielded here.
            if not finished:
                self._fail_quietly(
                    context.task_id,
                    "CLIENT_DISCONNECTED",
                    "Client disconnected before completion",
                    steps,
                )
            raise
        except asyncio.CancelledError:
            self._fail_quietly(
                context.task_id,
                "CLIENT_DISCONNECTED",
                "Client disconnected before completion",
                steps,
            )
            raise
        except PersistenceError:
            # Persistence operations here are atomic, so a failure
            # left no partial write: the task stays in its prior
            # state for completion retry or restart reconciliation
            # instead of being marked failed with its answer lost.
            raise
        except Exception:
            self._fail_quietly(
                context.task_id,
                "INTERNAL_ERROR",
                "Agent execution failed",
                steps,
            )
            raise

    def _fail_quietly(
        self,
        task_id: str,
        code: str,
        message: str,
        steps: list[dict] | None = None,
    ) -> None:
        try:
            self.repository.fail_task(
                task_id,
                error_code=code,
                error_message=message,
                steps=steps or [],
            )
        except PersistenceError:
            log_event(
                logger,
                logging.ERROR,
                "persistence.failed",
                operation="fail_task",
                task_id=task_id,
                error_code=code,
            )
