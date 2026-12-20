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


DEFAULT_MAX_TOOL_CALLS_PER_TURN = 8
MAX_TOOL_CALLS_PER_TURN_CEILING = 32
DEFAULT_MAX_TOOL_RESULT_CHARS = 20_000
MIN_MAX_TOOL_RESULT_CHARS = 512
MAX_TOOL_RESULT_CHARS_CEILING = 1_000_000


def validate_max_tool_calls_per_turn(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("max_tool_calls_per_turn must be an integer")
    if not 1 <= value <= MAX_TOOL_CALLS_PER_TURN_CEILING:
        raise ValueError(
            "max_tool_calls_per_turn must be between 1 and "
            f"{MAX_TOOL_CALLS_PER_TURN_CEILING}"
        )
    return value


def validate_max_tool_result_chars(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("max_tool_result_chars must be an integer")
    if not MIN_MAX_TOOL_RESULT_CHARS <= value <= MAX_TOOL_RESULT_CHARS_CEILING:
        raise ValueError(
            "max_tool_result_chars must be between "
            f"{MIN_MAX_TOOL_RESULT_CHARS} and "
            f"{MAX_TOOL_RESULT_CHARS_CEILING}"
        )
    return value


def truncate_text(text: str, limit: int, *, label: str) -> str:
    """Bound ``text`` to ``limit`` chars with an explicit marker.

    The marker states the original length so a truncated tool result
    or model answer is never mistaken for the complete output.  The
    returned string is at most ``limit`` chars, marker included.
    """
    if len(text) <= limit:
        return text
    marker = (
        f"\n[{label} truncated: original {len(text)} chars, "
        f"limit {limit} chars]"
    )
    return text[: limit - len(marker)] + marker


def log_text_truncated(
    logger: logging.Logger,
    *,
    event: str,
    request_id: str | None,
    original_chars: int,
    limit: int,
    tool: str | None = None,
) -> None:
    fields: dict[str, object] = {
        "event": event,
        "request_id": request_id,
        "original_chars": original_chars,
        "limit": limit,
    }
    if tool is not None:
        fields["tool"] = tool
    logger.info(
        json.dumps(fields, ensure_ascii=False, separators=(",", ":"))
    )


def cap_tool_calls(
    calls: list[ToolCall], limit: int
) -> tuple[list[ToolCall], int]:
    """Keep at most ``limit`` calls from one model turn.

    Excess calls are dropped before they enter the conversation history,
    so they are never executed and never create approvals.  Returns the
    kept calls and how many were dropped.
    """
    kept = calls[:limit]
    return kept, len(calls) - len(kept)


def tool_call_truncation_notice(
    *, requested: int, limit: int, dropped: int
) -> Message:
    return Message(
        role="user",
        content=(
            f"[tool-call limit] Your previous turn requested {requested} "
            f"tool calls, above the per-turn limit of {limit}. Only the "
            f"first {limit} were kept for execution; {dropped} "
            "tool call(s) were dropped and not executed. Re-issue any "
            "that are still needed "
            f"in a later turn, at most {limit} per turn."
        ),
    )


APPROVAL_PAUSE_DROPPED_ERROR_CODE = "TOOL_CALL_DROPPED_APPROVAL_PAUSE"
APPROVAL_PAUSE_DROPPED_MESSAGE = (
    "not executed: the run paused for human approval of an earlier "
    "tool call in the same turn; re-issue this call if it is still "
    "needed"
)


def approval_pause_dropped_steps(
    calls: list[ToolCall], first_step_number: int
) -> list[ToolExecutionStep]:
    """Record calls left over when a turn pauses for approval.

    Only the first approval-required call parks; the rest of the turn
    never executes, and approving the parked call completes the task
    without resuming the model.  Recording each leftover call as a
    cancelled step keeps it visible in the run result, the stream,
    and the persisted task instead of silently discarding it.
    """
    return [
        ToolExecutionStep(
            step=first_step_number + index,
            tool_call_id=call.id,
            tool=call.name,
            arguments=call.arguments,
            status="cancelled",
            error_code=APPROVAL_PAUSE_DROPPED_ERROR_CODE,
            error_message=APPROVAL_PAUSE_DROPPED_MESSAGE,
            duration_ms=0,
        )
        for index, call in enumerate(calls)
    ]


def log_tool_calls_dropped_approval_pause(
    logger: logging.Logger,
    *,
    request_id: str,
    calls: list[ToolCall],
) -> None:
    logger.info(
        json.dumps(
            {
                "event": "agent.tool_calls.dropped_approval_pause",
                "request_id": request_id,
                "dropped": len(calls),
                "tools": [call.name for call in calls],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


def log_tool_calls_truncated(
    logger: logging.Logger,
    *,
    request_id: str,
    requested: int,
    limit: int,
    dropped: int,
) -> None:
    logger.info(
        json.dumps(
            {
                "event": "agent.tool_calls.truncated",
                "request_id": request_id,
                "requested": requested,
                "limit": limit,
                "dropped": dropped,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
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
        truncated_tool_calls: int = 0,
        dropped_tool_calls: int = 0,
    ) -> None:
        super().__init__(str(error))
        self.error = error
        self.result = AgentRunResult(
            request_id=request_id,
            steps=[step.model_copy(deep=True) for step in steps],
            model_calls=model_calls,
            truncated_tool_calls=truncated_tool_calls,
            dropped_tool_calls=dropped_tool_calls,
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
    max_result_chars: int = DEFAULT_MAX_TOOL_RESULT_CHARS,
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
                # Validate before parking: an approval for missing,
                # invalid, or extra arguments could only fail after a
                # human reviewed it.  Raising here yields a failed
                # step fed back to the model, with no approval created.
                spec.validated_values(call.arguments)
                error_code = "APPROVAL_REQUIRED"
                error_message = "human approval is required before execution"
            else:
                raw_result = await registry.execute_async(
                    call.name,
                    call.arguments,
                )
                # Bound once, here, so the persisted step and the
                # message fed back to the model are identical.
                result = truncate_text(
                    raw_result, max_result_chars, label="tool result"
                )
                if len(result) != len(raw_result):
                    log_text_truncated(
                        logger,
                        event="agent.tool_result.truncated",
                        request_id=request_id,
                        original_chars=len(raw_result),
                        limit=max_result_chars,
                        tool=call.name,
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
