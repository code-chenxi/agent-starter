"""Framework-free bounded loop for model and tool turns."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Iterable
from uuid import uuid4

from pydantic import ValidationError

from app.agent.models import AgentEvent, AgentRunResult, ToolExecutionStep
from app.agent.runtime import (
    DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
    DEFAULT_MAX_TOOL_CALLS_PER_TURN,
    DEFAULT_MAX_TOOL_RESULT_CHARS,
    AgentModelCallError,
    add_usage,
    approval_pause_dropped_steps,
    cap_tool_calls,
    chunk_text,
    execute_tool_call,
    log_text_truncated,
    log_tool_calls_dropped_approval_pause,
    log_tool_calls_truncated,
    summarize_arguments,
    tool_call_truncation_notice,
    truncate_text,
    validate_max_tool_argument_chars,
    validate_max_tool_calls_per_turn,
    validate_max_tool_result_chars,
)
from app.models.base import (
    Message,
    ModelClient,
    ModelClientError,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
    ToolCall,
)
from app.observability.context import bind_request_id, get_request_id
from app.observability.logging import log_event
from app.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a concise assistant. Use the supplied tools when they help, "
    "inspect every tool result, and return a final answer when done."
)


def _log_event(event: str, **fields: object) -> None:
    log_event(logger, logging.INFO, event, **fields)  # type: ignore[arg-type]


class AgentLoop:
    def __init__(
        self,
        model_client: ModelClient,
        registry: ToolRegistry,
        *,
        max_steps: int = 6,
        max_tool_calls_per_turn: int = DEFAULT_MAX_TOOL_CALLS_PER_TURN,
        max_tool_result_chars: int = DEFAULT_MAX_TOOL_RESULT_CHARS,
        max_tool_argument_chars: int = DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
        allowed_tools: Iterable[str] | None = None,
    ) -> None:
        if not 1 <= max_steps <= 20:
            raise ValueError("max_steps must be between 1 and 20")
        self.model_client = model_client
        self.registry = registry
        self.max_steps = max_steps
        self.max_tool_calls_per_turn = validate_max_tool_calls_per_turn(
            max_tool_calls_per_turn
        )
        self.max_tool_result_chars = validate_max_tool_result_chars(
            max_tool_result_chars
        )
        self.max_tool_argument_chars = validate_max_tool_argument_chars(
            max_tool_argument_chars
        )
        self.allowed_tools = frozenset(
            registry.names() if allowed_tools is None else allowed_tools
        )

    async def run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        final_result: AgentRunResult | None = None
        try:
            async for event in self.stream(text, request_id=request_id):
                if event.type == "done":
                    final_result = AgentRunResult.model_validate(event.data["result"])
        except AgentModelCallError as exc:
            raise exc.error from exc
        if final_result is None:
            raise RuntimeError("Agent stream ended without a result")
        return final_result

    async def stream(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AsyncIterator[AgentEvent]:
        # Bind the run's request id for the whole stream so
        # downstream model/tool logs correlate even when the run
        # is driven programmatically with an explicit id and no
        # HTTP middleware bound one.  The binding is restored
        # when the stream finishes, fails, or is closed.
        active_request_id = request_id or get_request_id() or uuid4().hex
        with bind_request_id(active_request_id):
            inner = self._stream(text, active_request_id)
            try:
                async for event in inner:
                    yield event
            finally:
                # Closing this wrapper must close the inner
                # stream synchronously, not leave it to the
                # async-generator finalizer.
                await inner.aclose()

    async def _stream(
        self,
        text: str,
        active_request_id: str,
    ) -> AsyncIterator[AgentEvent]:
        yield AgentEvent(
            type="status",
            data={
                "stage": "started",
                "request_id": active_request_id,
                "max_steps": self.max_steps,
                "max_tool_calls_per_turn": self.max_tool_calls_per_turn,
            },
        )
        messages = [
            Message(role="system", content=SYSTEM_PROMPT),
            Message(role="user", content=text),
        ]
        tool_schemas = [
            schema
            for schema in self.registry.schemas()
            if schema.name in self.allowed_tools
        ]
        steps: list[ToolExecutionStep] = []
        total_usage = ModelUsage()
        model_calls = 0
        truncated_tool_calls = 0
        dropped_tool_calls = 0

        while model_calls < self.max_steps:
            try:
                response = await self.model_client.generate(messages, tool_schemas)
                try:
                    response = ModelResponse.model_validate(response)
                except ValidationError as exc:
                    raise ModelResponseError(
                        "model response validation failed"
                    ) from exc
            except ModelClientError as exc:
                # A truncated/filtered call still consumed tokens:
                # when the provider reported usage on the error,
                # count the call and its usage in the run totals
                # even though no answer was produced.
                if exc.usage is not None:
                    model_calls += 1
                    total_usage = add_usage(total_usage, exc.usage)
                raise AgentModelCallError(
                    exc,
                    request_id=active_request_id,
                    steps=steps,
                    model_calls=model_calls,
                    usage=total_usage,
                    truncated_tool_calls=truncated_tool_calls,
                    dropped_tool_calls=dropped_tool_calls,
                ) from exc
            model_calls += 1
            total_usage = add_usage(total_usage, response.usage)
            if response.content is not None:
                bounded_content = truncate_text(
                    response.content,
                    self.max_tool_result_chars,
                    label="model content",
                )
                if len(bounded_content) != len(response.content):
                    log_text_truncated(
                        logger,
                        event="agent.model_content.truncated",
                        request_id=active_request_id,
                        original_chars=len(response.content),
                        limit=self.max_tool_result_chars,
                    )
                    response = response.model_copy(
                        update={"content": bounded_content}
                    )

            if not response.tool_calls:
                result = AgentRunResult(
                    request_id=active_request_id,
                    content=response.content,
                    steps=steps,
                    model_calls=model_calls,
                    truncated_tool_calls=truncated_tool_calls,
                    dropped_tool_calls=dropped_tool_calls,
                    usage=total_usage,
                    stopped_reason="completed",
                )
                _log_event(
                    "agent.run.finished",
                    request_id=active_request_id,
                    stopped_reason=result.stopped_reason,
                    model_calls=model_calls,
                    tool_steps=len(steps),
                )
                for chunk in chunk_text(response.content or ""):
                    yield AgentEvent(type="token", data={"text": chunk})
                yield AgentEvent(
                    type="done",
                    data={
                        "ok": True,
                        "result": result.model_dump(mode="json"),
                    },
                )
                return

            kept_calls, dropped_calls = cap_tool_calls(
                response.tool_calls, self.max_tool_calls_per_turn
            )
            if dropped_calls:
                truncated_tool_calls += dropped_calls
                log_tool_calls_truncated(
                    logger,
                    request_id=active_request_id,
                    requested=len(response.tool_calls),
                    limit=self.max_tool_calls_per_turn,
                    dropped=dropped_calls,
                )
            messages.append(
                Message(
                    role="assistant",
                    content=response.content,
                    # History copies are bounded so oversized
                    # arguments are not replayed to the model;
                    # execution below uses the complete originals.
                    tool_calls=[
                        call.model_copy(
                            update={
                                "arguments": summarize_arguments(
                                    call.arguments,
                                    self.max_tool_argument_chars,
                                )[0]
                            }
                        )
                        for call in kept_calls
                    ],
                )
            )
            approval_step: ToolExecutionStep | None = None
            for call_index, call in enumerate(kept_calls):
                next_step = len(steps) + 1
                yield AgentEvent(
                    type="tool_call",
                    data={
                        "step": next_step,
                        "tool_call_id": call.id,
                        "tool": call.name,
                        "arguments": summarize_arguments(
                                call.arguments,
                                self.max_tool_argument_chars,
                            )[0],
                    },
                )
                step, tool_message = await self._execute_call(
                    call,
                    next_step,
                    active_request_id,
                )
                steps.append(step)
                yield AgentEvent(
                    type="tool_result",
                    data={"step": step.model_dump(mode="json")},
                )
                if step.status == "pending_approval":
                    approval_step = step
                    leftover_calls = kept_calls[call_index + 1 :]
                    if leftover_calls:
                        dropped_tool_calls += len(leftover_calls)
                        log_tool_calls_dropped_approval_pause(
                            logger,
                            request_id=active_request_id,
                            calls=leftover_calls,
                        )
                        dropped_steps = approval_pause_dropped_steps(
                            leftover_calls,
                            len(steps) + 1,
                            max_argument_chars=(
                                self.max_tool_argument_chars
                            ),
                        )
                        for dropped_call, dropped_step in zip(
                            leftover_calls, dropped_steps, strict=True
                        ):
                            yield AgentEvent(
                                type="tool_call",
                                data={
                                    "step": dropped_step.step,
                                    "tool_call_id": dropped_call.id,
                                    "tool": dropped_call.name,
                                    "arguments": summarize_arguments(
                                        dropped_call.arguments,
                                        self.max_tool_argument_chars,
                                    )[0],
                                },
                            )
                            steps.append(dropped_step)
                            yield AgentEvent(
                                type="tool_result",
                                data={
                                    "step": dropped_step.model_dump(
                                        mode="json"
                                    )
                                },
                            )
                    break
                messages.append(tool_message)

            if dropped_calls and approval_step is None:
                messages.append(
                    tool_call_truncation_notice(
                        requested=len(response.tool_calls),
                        limit=self.max_tool_calls_per_turn,
                        dropped=dropped_calls,
                    )
                )

            if approval_step is not None:
                result = AgentRunResult(
                    request_id=active_request_id,
                    content=None,
                    steps=steps,
                    model_calls=model_calls,
                    truncated_tool_calls=truncated_tool_calls,
                    dropped_tool_calls=dropped_tool_calls,
                    usage=total_usage,
                    stopped_reason="approval_required",
                )
                _log_event(
                    "agent.run.finished",
                    request_id=active_request_id,
                    stopped_reason=result.stopped_reason,
                    model_calls=model_calls,
                    tool_steps=len(steps),
                )
                yield AgentEvent(
                    type="done",
                    data={
                        "ok": True,
                        "status": "approval_required",
                        "result": result.model_dump(mode="json"),
                    },
                )
                return

        result = AgentRunResult(
            request_id=active_request_id,
            content=None,
            steps=steps,
            model_calls=model_calls,
            truncated_tool_calls=truncated_tool_calls,
            dropped_tool_calls=dropped_tool_calls,
            usage=total_usage,
            stopped_reason="max_steps",
        )
        _log_event(
            "agent.run.finished",
            request_id=active_request_id,
            stopped_reason=result.stopped_reason,
            model_calls=model_calls,
            tool_steps=len(steps),
        )
        yield AgentEvent(
            type="done",
            data={
                "ok": False,
                "reason": "max_steps",
                "result": result.model_dump(mode="json"),
            },
        )

    async def _execute_call(
        self,
        call: ToolCall,
        step_number: int,
        request_id: str,
    ) -> tuple[ToolExecutionStep, Message]:
        return await execute_tool_call(
            call,
            step_number,
            request_id,
            registry=self.registry,
            allowed_tools=self.allowed_tools,
            logger=logger,
            max_result_chars=self.max_tool_result_chars,
            max_argument_chars=self.max_tool_argument_chars,
        )
