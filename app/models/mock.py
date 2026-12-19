"""Deterministic offline model client used by tests and local development."""

from __future__ import annotations

import re

from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelUsage,
    ToolCall,
    ToolSchema,
)

CHINESE_MULTI_STEP = re.compile(
    r"^计算\s*(.+?)\s*乘以\s*(.+?)\s*[，,]\s*然后把结果添加到待办事项中[。.]?$"
)
MULTI_STEP = re.compile(r"^multi\s+(.+?)\s*->\s*(.+)$")


def _usage(messages: list[Message], response_content: str) -> ModelUsage:
    prompt_chars = sum(len(message.content or "") for message in messages)
    prompt_tokens = max(1, prompt_chars // 4)
    completion_tokens = max(1, len(response_content) // 4)
    return ModelUsage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )


def _tool_result_map(messages: list[Message]) -> dict[str, str]:
    return {
        message.tool_call_id: message.content or ""
        for message in messages
        if message.role == "tool" and message.tool_call_id
    }


def _next_call_id(messages: list[Message]) -> str:
    count = sum(len(message.tool_calls) for message in messages)
    return f"call_{count + 1}"


def _tool_call(name: str, arguments: dict, call_id: str) -> ModelResponse:
    return ModelResponse(
        tool_calls=[ToolCall(id=call_id, name=name, arguments=arguments)],
        usage=ModelUsage(prompt_tokens=12, completion_tokens=6),
    )


class MockModelClient(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        user_index = max(
            (index for index, message in enumerate(messages) if message.role == "user"),
            default=len(messages) - 1,
        )
        user_messages = [
            message.content or ""
            for message in messages[: user_index + 1]
            if message.role == "user"
        ]
        user_text = user_messages[-1].strip() if user_messages else ""
        trailing = messages[user_index + 1 :]
        results = _tool_result_map(trailing)
        call_id = _next_call_id(trailing)

        if user_text.startswith("calc "):
            expr = user_text[5:].strip()
            if results:
                result = next(iter(results.values()))
                return self._final(result, messages)
            return _tool_call("calculator", {"expr": expr}, call_id)

        if user_text.startswith("todo "):
            text = user_text[5:].strip()
            if results:
                result = next(iter(results.values()))
                return self._final(result, messages)
            return _tool_call("make_todo", {"text": text}, call_id)

        if user_text.startswith("wordcount "):
            text = user_text[len("wordcount ") :].strip()
            if results:
                return self._final(next(iter(results.values())), messages)
            return _tool_call("word_count", {"text": text}, call_id)

        if user_text.startswith("convert "):
            parts = user_text.split()
            if len(parts) == 4:
                if results:
                    return self._final(next(iter(results.values())), messages)
                try:
                    value: float | str = float(parts[1])
                except ValueError:
                    value = parts[1]
                return _tool_call(
                    "convert_units",
                    {
                        "value": value,
                        "from_unit": parts[2].lower(),
                        "to_unit": parts[3].lower(),
                    },
                    call_id,
                )

        if user_text.startswith("delete "):
            record_id = user_text[len("delete ") :].strip()
            if results:
                return self._final(next(iter(results.values())), messages)
            return _tool_call(
                "delete_record",
                {"record_id": record_id},
                call_id,
            )

        match = MULTI_STEP.match(user_text)
        if match:
            expr, task = match.groups()
            return self._multi_step(messages, results, call_id, expr, task)

        match = CHINESE_MULTI_STEP.match(user_text)
        if match:
            number, multiplier = match.groups()
            expr = f"{number}*{multiplier}"
            return self._multi_step(
                messages,
                results,
                call_id,
                expr,
                "计算结果开会",
            )

        return ModelResponse(
            content="试试 calc 12*8+5、todo 明天下午3点开会，或 multi 23*4 -> 开会",
            usage=_usage(messages, "试试 calc 12*8+5"),
        )

    def _multi_step(
        self,
        messages: list[Message],
        results: dict[str, str],
        call_id: str,
        expr: str,
        task: str,
    ) -> ModelResponse:
        ordered_results = list(results.values())
        if not ordered_results:
            return _tool_call("calculator", {"expr": expr}, call_id)
        if len(ordered_results) == 1:
            result = ordered_results[0]
            todo_text = task.replace("{result}", result)
            if "{result}" not in task:
                todo_text = f"{task}: {result}"
            return _tool_call("make_todo", {"text": todo_text}, call_id)
        return self._final(ordered_results[-1], messages)

    @staticmethod
    def _final(content: str, messages: list[Message]) -> ModelResponse:
        return ModelResponse(
            content=content,
            usage=_usage(messages, content),
        )
