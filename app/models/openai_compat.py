"""Async OpenAI-compatible chat-completions client."""

from __future__ import annotations

import json
from typing import Any

import httpx
from pydantic import ValidationError

from app.models.base import (
    Message,
    ModelClient,
    ModelConfigurationError,
    ModelProviderError,
    ModelResponse,
    ModelResponseError,
    ModelTimeoutError,
    ModelTransientError,
    ModelUsage,
    ToolCall,
    ToolSchema,
)


class OpenAICompatibleClient(ModelClient):
    mode = "real"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout_seconds: float = 30.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key.strip():
            raise ModelConfigurationError("model API key is required")
        if not base_url.strip():
            raise ModelConfigurationError("model base URL is required")
        if not model_name.strip():
            raise ModelConfigurationError("model name is required")
        self._api_key = api_key.strip()
        self._base_url = base_url.rstrip("/")
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._http_client = http_client

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        payload: dict[str, Any] = {
            "model": self._model_name,
            "messages": [message.to_wire() for message in messages],
        }
        if tools:
            payload["tools"] = [tool.to_wire() for tool in tools]
            payload["tool_choice"] = "auto"

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/chat/completions"

        try:
            if self._http_client is not None:
                response = await self._http_client.post(
                    url, json=payload, headers=headers
                )
            else:
                async with httpx.AsyncClient(
                    timeout=self._timeout_seconds
                ) as client:
                    response = await client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise ModelTimeoutError("model request timed out") from exc
        except httpx.RequestError as exc:
            raise ModelTransientError("model provider is unreachable") from exc

        if response.status_code >= 400:
            self._raise_http_error(response.status_code)

        try:
            body = response.json()
        except ValueError as exc:
            raise ModelResponseError("model provider returned invalid JSON") from exc
        return self._parse_response(body)

    @staticmethod
    def _raise_http_error(status_code: int) -> None:
        if status_code in {408, 409, 425, 429} or status_code >= 500:
            raise ModelTransientError(
                f"model provider returned HTTP {status_code}",
                status_code=status_code,
            )
        raise ModelProviderError(
            f"model provider returned HTTP {status_code}",
            status_code=status_code,
        )

    @staticmethod
    def _parse_response(body: Any) -> ModelResponse:
        if not isinstance(body, dict):
            raise ModelResponseError("model response must be an object")
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ModelResponseError("model response has no choices")
        first = choices[0]
        if not isinstance(first, dict) or not isinstance(
            first.get("message"), dict
        ):
            raise ModelResponseError("model response has no message")

        message = first["message"]
        content = message.get("content")
        if content is not None and not isinstance(content, str):
            raise ModelResponseError("model message content must be a string")

        raw_tool_calls = message.get("tool_calls") or []
        if not isinstance(raw_tool_calls, list):
            raise ModelResponseError("model tool_calls must be a list")

        tool_calls: list[ToolCall] = []
        for raw_call in raw_tool_calls:
            if not isinstance(raw_call, dict):
                raise ModelResponseError("tool call must be an object")
            function = raw_call.get("function")
            if not isinstance(function, dict):
                raise ModelResponseError("tool call is missing function data")
            raw_arguments = function.get("arguments", "{}")
            if isinstance(raw_arguments, str):
                try:
                    arguments = json.loads(raw_arguments or "{}")
                except json.JSONDecodeError as exc:
                    raise ModelResponseError(
                        "tool call arguments are not valid JSON"
                    ) from exc
            elif isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                raise ModelResponseError("tool call arguments must be an object")
            if not isinstance(arguments, dict):
                raise ModelResponseError("tool call arguments must be an object")
            try:
                tool_calls.append(
                    ToolCall(
                        id=raw_call.get("id"),
                        name=function.get("name"),
                        arguments=arguments,
                    )
                )
            except ValidationError as exc:
                raise ModelResponseError("tool call validation failed") from exc

        usage_data = body.get("usage") or {}
        if not isinstance(usage_data, dict):
            raise ModelResponseError("model usage must be an object")
        try:
            usage = ModelUsage(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            )
            return ModelResponse(
                content=content,
                tool_calls=tool_calls,
                usage=usage,
            )
        except ValidationError as exc:
            raise ModelResponseError("model response validation failed") from exc
