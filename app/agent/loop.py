"""Framework-free bounded loop for model and tool turns."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from time import perf_counter

from pydantic import ValidationError

from app.agent.models import AgentRunResult, ToolExecutionStep
from app.models.base import (
    Message,
    ModelClient,
    ModelClientError,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
    ToolCall,
)
from app.tools.registry import (
    ToolArgumentsError,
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

    async def run(self, text: str) -> AgentRunResult:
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
                return AgentRunResult(
                    content=response.content,
                    steps=steps,
                    model_calls=model_calls,
                    usage=total_usage,
                    stopped_reason="completed",
                )

            messages.append(
                Message(
                    role="assistant",
                    content=response.content,
                    tool_calls=response.tool_calls,
                )
            )
            for call in response.tool_calls:
                step, tool_message = self._execute_call(call, len(steps) + 1)
                steps.append(step)
                messages.append(tool_message)

        return AgentRunResult(
            content=None,
            steps=steps,
            model_calls=model_calls,
            usage=total_usage,
            stopped_reason="max_steps",
        )

    def _execute_call(
        self,
        call: ToolCall,
        step_number: int,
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
                result = self.registry.execute(call.name, call.arguments)
        except ToolNotFoundError:
            error_code = "TOOL_NOT_FOUND"
            error_message = "tool is not registered"
        except ToolArgumentsError:
            error_code = "TOOL_ARGUMENTS_INVALID"
            error_message = "tool arguments are invalid"
        except Exception:
            logger.exception("Agent tool execution failed: tool=%s", call.name)
            error_code = "TOOL_EXECUTION_FAILED"
            error_message = "tool execution failed"

        if error_code in {"TOOL_NOT_ALLOWED", "TOOL_NOT_FOUND"}:
            status = "rejected"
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
