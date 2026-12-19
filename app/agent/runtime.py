"""Shared execution primitives for manual and framework-backed Agent loops."""

from __future__ import annotations

import json
import logging
from time import perf_counter

from app.agent.models import AgentRunResult, ToolExecutionStep
from app.models.base import Message, ModelClientError, ModelUsage, ToolCall
from app.tools.registry import (
    ToolArgumentsError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolRegistry,
    ToolTimeoutError,
)


class AgentModelCallError(Exception):
    """Attach partial run state to a mid-run model client failure."""

    def __init__(
        self,
        error: ModelClientError,
        *,
        request_id: str,
        steps: list[ToolExecutionStep],
        model_calls: int,
        usage: ModelUsage,
    ) -> None:
        super().__init__(str(error))
        self.error = error
        self.result = AgentRunResult(
            request_id=request_id,
            steps=[step.model_copy(deep=True) for step in steps],
            model_calls=model_calls,
            usage=usage.model_copy(deep=True),
            stopped_reason="model_error",
        )


def add_usage(total: ModelUsage, current: ModelUsage) -> ModelUsage:
    return ModelUsage(
        prompt_tokens=total.prompt_tokens + current.prompt_tokens,
        completion_tokens=total.completion_tokens + current.completion_tokens,
        total_tokens=total.total_tokens + current.total_tokens,
    )


def chunk_text(content: str, chunk_size: int = 16) -> list[str]:
    return [
        content[index : index + chunk_size]
        for index in range(0, len(content), chunk_size)
    ]


def tool_error_content(code: str, message: str) -> str:
    return json.dumps(
        {"ok": False, "error": {"code": code, "message": message}},
        ensure_ascii=False,
        separators=(",", ":"),
    )


async def execute_tool_call(
    call: ToolCall,
    step_number: int,
    request_id: str,
    *,
    registry: ToolRegistry,
    allowed_tools: frozenset[str],
    logger: logging.Logger,
) -> tuple[ToolExecutionStep, Message]:
    started = perf_counter()
    status = "completed"
    result: str | None = None
    error_code: str | None = None
    error_message: str | None = None

    try:
        if call.name not in registry.names():
            error_code = "TOOL_NOT_FOUND"
            error_message = "tool is not registered"
        elif call.name not in allowed_tools:
            error_code = "TOOL_NOT_ALLOWED"
            error_message = "tool is not allowed for this agent"
        else:
            spec = registry.get(call.name)
            if spec.requires_approval:
                error_code = "APPROVAL_REQUIRED"
                error_message = "human approval is required before execution"
            else:
                result = await registry.execute_async(
                    call.name,
                    call.arguments,
                )
    except ToolNotFoundError:
        error_code = "TOOL_NOT_FOUND"
        error_message = "tool is not registered"
    except ToolArgumentsError:
        error_code = "TOOL_ARGUMENTS_INVALID"
        error_message = "tool arguments are invalid"
    except ToolTimeoutError:
        logger.warning(
            "Agent tool execution timed out: tool=%s",
            call.name,
        )
        error_code = "TOOL_TIMEOUT"
        error_message = "tool execution timed out"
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
    logger.info(
        json.dumps(
            {
                "event": "agent.tool.executed",
                "request_id": request_id,
                "step": step.step,
                "tool_call_id": step.tool_call_id,
                "tool": step.tool,
                "status": step.status,
                "error_code": step.error_code,
                "duration_ms": step.duration_ms,
                "argument_keys": sorted(step.arguments),
                "argument_count": len(step.arguments),
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )
    content = (
        result or ""
        if status == "completed"
        else tool_error_content(
            error_code or "TOOL_ERROR",
            error_message or "",
        )
    )
    return step, Message(
        role="tool",
        name=call.name,
        tool_call_id=call.id,
        content=content,
    )
