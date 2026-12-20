"""Application service that runs the Agent Loop and shapes public results."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from uuid import uuid4

from app.agent.loop import AgentLoop
from app.agent.models import AgentEvent, AgentRunResult
from app.agent.runtime import (
    DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
    DEFAULT_MAX_TOOL_CALLS_PER_TURN,
    DEFAULT_MAX_TOOL_RESULT_CHARS,
    AgentModelCallError,
)
from app.core.errors import (
    AGENT_MAX_STEPS_EXCEEDED,
    ErrorSpec,
    agent_step_error_spec,
    model_error_spec,
)
from app.frameworks.langgraph_adapter import LangGraphAgent
from app.models.base import ModelClient, ModelClientError
from app.observability.context import get_request_id
from app.observability.logging import log_event
from app.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class AgentService:
    def __init__(
        self,
        model_client: ModelClient,
        registry: ToolRegistry,
        *,
        max_steps: int = 6,
        max_tool_calls_per_turn: int = DEFAULT_MAX_TOOL_CALLS_PER_TURN,
        max_tool_result_chars: int = DEFAULT_MAX_TOOL_RESULT_CHARS,
        max_tool_argument_chars: int = DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
        orchestrator: str = "manual",
    ) -> None:
        normalized = orchestrator.strip().lower()
        if normalized == "manual":
            runner = AgentLoop(
                model_client,
                registry,
                max_steps=max_steps,
                max_tool_calls_per_turn=max_tool_calls_per_turn,
                max_tool_result_chars=max_tool_result_chars,
                max_tool_argument_chars=max_tool_argument_chars,
            )
        elif normalized == "langgraph":
            runner = LangGraphAgent(
                model_client,
                registry,
                max_steps=max_steps,
                max_tool_calls_per_turn=max_tool_calls_per_turn,
                max_tool_result_chars=max_tool_result_chars,
                max_tool_argument_chars=max_tool_argument_chars,
            )
        else:
            raise ValueError(f"unsupported orchestrator: {orchestrator}")
        self.orchestrator = normalized
        self.loop = runner

    async def run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        try:
            return await self._collect_run(text, request_id=request_id)
        except AgentModelCallError as exc:
            raise exc.error from exc

    async def run_for_execution(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        """Run while retaining partial state if a model call fails."""
        return await self._collect_run(text, request_id=request_id)

    async def _collect_run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        # Resolve the id here, not only inside the loop, so the
        # failure/cancellation logs below carry the same id the
        # run itself used even when the caller passed none and
        # no HTTP middleware bound one.
        active_request_id = request_id or get_request_id() or uuid4().hex
        final_result: AgentRunResult | None = None
        try:
            async for event in self.loop.stream(
                text, request_id=active_request_id
            ):
                if event.type == "done":
                    final_result = AgentRunResult.model_validate(
                        event.data["result"]
                    )
        except AgentModelCallError as exc:
            log_event(
                logger,
                logging.WARNING,
                "agent.model.failed",
                code=model_error_spec(exc.error).code,
                request_id=exc.result.request_id,
            )
            raise
        except asyncio.CancelledError:
            log_event(
                logger,
                logging.INFO,
                "agent.run.cancelled",
                orchestrator=self.orchestrator,
                request_id=active_request_id,
            )
            raise
        except ModelClientError as exc:
            log_event(
                logger,
                logging.WARNING,
                "agent.model.failed",
                code=model_error_spec(exc).code,
                request_id=active_request_id,
            )
            raise
        if final_result is None:
            raise RuntimeError("Agent stream ended without a result")
        return final_result

    async def stream(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AsyncIterator[AgentEvent]:
        active_request_id = request_id or get_request_id() or uuid4().hex
        try:
            async for event in self.loop.stream(
                text, request_id=active_request_id
            ):
                if event.type != "done":
                    yield event
                    continue

                run_result = AgentRunResult.model_validate(event.data["result"])
                error = self.error_for(run_result)
                if error is None:
                    yield event
                    return

                yield AgentEvent(
                    type="error",
                    data={
                        "error": {
                            **error.to_detail(),
                            "request_id": run_result.request_id,
                        },
                    },
                )
                yield AgentEvent(
                    type="done",
                    data={
                        "ok": False,
                        "request_id": run_result.request_id,
                        "reason": run_result.stopped_reason,
                        "result": run_result.model_dump(mode="json"),
                    },
                )
                return
        except AgentModelCallError as exc:
            error = model_error_spec(exc.error)
            log_event(
                logger,
                logging.WARNING,
                "agent.model.failed",
                code=error.code,
                request_id=exc.result.request_id,
            )
            error_event, done_event = self._model_failure_events(
                exc.error,
                request_id=exc.result.request_id,
                result=exc.result,
            )
            yield error_event
            yield done_event
            return
        except asyncio.CancelledError:
            log_event(
                logger,
                logging.INFO,
                "agent.run.cancelled",
                orchestrator=self.orchestrator,
                request_id=active_request_id,
            )
            raise
        except ModelClientError as exc:
            error = model_error_spec(exc)
            log_event(
                logger,
                logging.WARNING,
                "agent.model.failed",
                code=error.code,
                request_id=active_request_id,
            )
            error_event, done_event = self._model_failure_events(
                exc,
                request_id=active_request_id,
            )
            yield error_event
            yield done_event

    @staticmethod
    def _model_failure_events(
        error: ModelClientError,
        *,
        request_id: str | None,
        result: AgentRunResult | None = None,
    ) -> tuple[AgentEvent, AgentEvent]:
        spec = model_error_spec(error)
        error_event = AgentEvent(
            type="error",
            data={
                "error": {
                    **spec.to_detail(),
                    "request_id": request_id or "",
                },
            },
        )
        done_data: dict[str, object] = {
            "ok": False,
            "request_id": request_id,
            "reason": "model_error",
        }
        if result is not None:
            done_data["result"] = result.model_dump(mode="json")
        return error_event, AgentEvent(type="done", data=done_data)

    @staticmethod
    def error_for(run: AgentRunResult) -> ErrorSpec | None:
        if run.stopped_reason == "approval_required":
            # The run is paused for human review, not failed.  An earlier
            # tool step may have failed before the model chose an action
            # that needs approval; that history must not swallow the
            # pending approval in either transport.
            return None
        for step in run.steps:
            if step.error_code and step.status != "pending_approval":
                return agent_step_error_spec(step.error_code)
        if run.stopped_reason == "max_steps":
            return AGENT_MAX_STEPS_EXCEEDED
        return None

    @staticmethod
    def to_response(run: AgentRunResult) -> dict:
        last_step = run.steps[-1] if run.steps else None
        return {
            "request_id": run.request_id,
            "status": (
                "approval_required"
                if run.stopped_reason == "approval_required"
                else run.stopped_reason
            ),
            "stopped_reason": run.stopped_reason,
            "tool": last_step.tool if last_step and last_step.status == "completed" else None,
            "args": (
                last_step.arguments
                if last_step and last_step.status == "completed"
                else {}
            ),
            "result": run.content or "",
            "steps": [step.model_dump() for step in run.steps],
            "model_calls": run.model_calls,
            "truncated_tool_calls": run.truncated_tool_calls,
            "dropped_tool_calls": run.dropped_tool_calls,
            "usage": run.usage.model_dump(),
        }
