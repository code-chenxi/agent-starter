"""Framework-free bounded loop for model and tool turns."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Iterable
from time import perf_counter
from uuid import uuid4

from pydantic import ValidationError

from app.agent.models import AgentEvent, AgentRunResult, ToolExecutionStep
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
    ToolCall,
)
from app.tools.registry import (
    ToolArgumentsError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolRegistry,
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a concise assistant. Use the supplied tools when they help, "
    "inspect every tool result, and return a final answer when done."
)


def _tool_error_content(code: str, message: str) -> str:
    return json.dumps(
        {"ok": False, "error": {"code": code, "message": message}},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def _add_usage(total: ModelUsage, current: ModelUsage) -> ModelUsage:
    return ModelUsage(
        prompt_tokens=total.prompt_tokens + current.prompt_tokens,
        completion_tokens=total.completion_tokens + current.completion_tokens,
        total_tokens=total.total_tokens + current.total_tokens,
    )


def _log_event(event: str, **fields: object) -> None:
    logger.info(
        json.dumps(
            {"event": event, **fields},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


def _chunk_text(content: str, chunk_size: int = 16) -> list[str]:
    return [
        content[index : index + chunk_size]
        for index in range(0, len(content), chunk_size)
    ]


class AgentLoop:
    def __init__(
        self,
        model_client: ModelClient,
        registry: ToolRegistry,
        *,
        max_steps: int = 6,
        allowed_tools: Iterable[str] | None = None,
    ) -> None:
        if not 1 <= max_steps <= 20:
            raise ValueError("max_steps must be between 1 and 20")
        self.model_client = model_client
        self.registry = registry
        self.max_steps = max_steps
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
        async for event in self.stream(text, request_id=request_id):
            if event.type == "done":
                final_result = AgentRunResult.model_validate(event.data["result"])
        if final_result is None:
            raise RuntimeError("Agent stream ended without a result")
        return final_result

    async def stream(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AsyncIterator[AgentEvent]:
        active_request_id = request_id or uuid4().hex
        yield AgentEvent(
            type="status",
            data={
                "stage": "started",
                "request_id": active_request_id,
                "max_steps": self.max_steps,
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

        while model_calls < self.max_steps:
            try:
                response = await self.model_client.generate(messages, tool_schemas)
                response = ModelResponse.model_validate(response)
            except ValidationError as exc:
                raise ModelResponseError(
                    "model response validation failed"
                ) from exc
            model_calls += 1
            total_usage = _add_usage(total_usage, response.usage)

            if not response.tool_calls:
                result = AgentRunResult(
                    request_id=active_request_id,
                    content=response.content,
                    steps=steps,
                    model_calls=model_calls,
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
                for chunk in _chunk_text(response.content or ""):
                    yield AgentEvent(type="token", data={"text": chunk})
                yield AgentEvent(
                    type="done",
                    data={
                        "ok": True,
                        "result": result.model_dump(mode="json"),
                    },
                )
                return

            messages.append(
                Message(
                    role="assistant",
                    content=response.content,
                    tool_calls=response.tool_calls,
                )
            )
            approval_step: ToolExecutionStep | None = None
            for call in response.tool_calls:
                next_step = len(steps) + 1
                yield AgentEvent(
                    type="tool_call",
                    data={
                        "step": next_step,
                        "tool_call_id": call.id,
                        "tool": call.name,
                        "arguments": call.arguments,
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
                    break
                messages.append(tool_message)

            if approval_step is not None:
                result = AgentRunResult(
                    request_id=active_request_id,
                    content=None,
                    steps=steps,
                    model_calls=model_calls,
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
        started = perf_counter()
        status = "completed"
        result: str | None = None
        error_code: str | None = None
        error_message: str | None = None

        try:
            if call.name not in self.registry.names():
                error_code = "TOOL_NOT_FOUND"
                error_message = "tool is not registered"
            elif call.name not in self.allowed_tools:
                error_code = "TOOL_NOT_ALLOWED"
                error_message = "tool is not allowed for this agent"
            else:
                spec = self.registry.get(call.name)
                if spec.requires_approval:
                    error_code = "APPROVAL_REQUIRED"
                    error_message = "human approval is required before execution"
                else:
                    result = await self.registry.execute_async(
                        call.name,
                        call.arguments,
                    )
        except ToolNotFoundError:
            error_code = "TOOL_NOT_FOUND"
            error_message = "tool is not registered"
        except ToolArgumentsError:
            error_code = "TOOL_ARGUMENTS_INVALID"
            error_message = "tool arguments are invalid"
        except ToolExecutionError as exc:
            logger.warning(
                "Agent tool execution failed: tool=%s reason=%s",
                call.name,
                exc.code,
            )
            error_code = "TOOL_EXECUTION_FAILED"
            error_message = "tool execution failed"
        except Exception:
            logger.exception("Agent tool execution failed: tool=%s", call.name)
            error_code = "TOOL_EXECUTION_FAILED"
            error_message = "tool execution failed"

        if error_code in {"TOOL_NOT_ALLOWED", "TOOL_NOT_FOUND"}:
            status = "rejected"
        elif error_code == "APPROVAL_REQUIRED":
            status = "pending_approval"
        elif error_code is not None:
            status = "failed"

        duration_ms = round((perf_counter() - started) * 1000, 3)
        step = ToolExecutionStep(
            step=step_number,
            tool_call_id=call.id,
            tool=call.name,
            arguments=call.arguments,
            status=status,
            result=result,
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
        )
        _log_event(
            "agent.tool.executed",
            request_id=request_id,
            step=step.step,
            tool_call_id=step.tool_call_id,
            tool=step.tool,
            status=step.status,
            error_code=step.error_code,
            duration_ms=step.duration_ms,
            argument_keys=sorted(step.arguments),
            argument_count=len(step.arguments),
        )
        if status == "completed":
            content = result or ""
        else:
            content = _tool_error_content(error_code or "TOOL_ERROR", error_message or "")
        message = Message(
            role="tool",
            name=call.name,
            tool_call_id=call.id,
            content=content,
        )
        return step, message
