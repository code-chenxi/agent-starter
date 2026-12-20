"""Persist Agent execution around the pure AgentService."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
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


class AgentExecutionStore:
    def __init__(
        self,
        service: AgentService,
        repository: SQLiteRepository,
    ) -> None:
        self.service = service
        self.repository = repository

    def prepare(
        self,
        text: str,
        request_id: str,
        conversation_id: str | None = None,
    ) -> ExecutionContext:
        if conversation_id:
            conversation = self.repository.get_conversation(conversation_id)
            if conversation is None:
                raise ConversationNotFoundError(conversation_id)
        else:
            conversation = self.repository.create_conversation(text[:80])

        task = self.repository.create_task(
            conversation.id,
            text,
            request_id,
        )
        self.repository.mark_task_running(task.id)
        self.repository.add_message(conversation.id, "user", text)
        return ExecutionContext(
            conversation_id=conversation.id,
            task_id=task.id,
        )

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

        self.repository.add_message(
            context.conversation_id,
            "assistant",
            result.content or "",
        )
        self.repository.complete_task(
            context.task_id,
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
                            self.repository.add_message(
                                context.conversation_id,
                                "assistant",
                                result.content or "",
                            )
                            self.repository.complete_task(
                                context.task_id,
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
