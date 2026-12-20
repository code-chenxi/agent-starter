"""Provider-independent message and response contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator

Role = Literal["system", "user", "assistant", "tool"]


class ToolCall(BaseModel):
    id: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)

    def to_wire(self) -> dict[str, Any]:
        import json

        return {
            "id": self.id,
            "type": "function",
            "function": {
                "name": self.name,
                "arguments": json.dumps(
                    self.arguments, ensure_ascii=False, separators=(",", ":")
                ),
            },
        }


class Message(BaseModel):
    role: Role
    content: str | None = None
    name: str | None = None
    tool_call_id: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_role_fields(self) -> Self:
        if self.role != "tool" and self.content is None and not self.tool_calls:
            raise ValueError("message requires content or tool calls")
        if self.role == "tool":
            if not self.tool_call_id:
                raise ValueError("tool messages require tool_call_id")
            if self.content is None:
                raise ValueError("tool messages require content")
        if self.tool_calls and self.role != "assistant":
            raise ValueError("only assistant messages may contain tool_calls")
        return self

    def to_wire(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"role": self.role}
        if self.content is not None or self.role in {"system", "user", "tool"}:
            payload["content"] = self.content or ""
        if self.name:
            payload["name"] = self.name
        if self.tool_call_id:
            payload["tool_call_id"] = self.tool_call_id
        if self.tool_calls:
            payload["tool_calls"] = [call.to_wire() for call in self.tool_calls]
        return payload


class ToolSchema(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)

    def to_wire(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ModelUsage(BaseModel):
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def populate_total(self) -> Self:
        calculated = self.prompt_tokens + self.completion_tokens
        if self.total_tokens == 0 and calculated:
            object.__setattr__(self, "total_tokens", calculated)
        elif self.total_tokens < calculated:
            raise ValueError("total_tokens cannot be less than its components")
        return self


class ModelResponse(BaseModel):
    content: str | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    usage: ModelUsage = Field(default_factory=ModelUsage)

    @model_validator(mode="after")
    def require_output(self) -> Self:
        blank_content = self.content is not None and not self.content.strip()
        if (self.content is None or blank_content) and not self.tool_calls:
            raise ValueError("model response must contain content or tool calls")
        call_ids = [call.id for call in self.tool_calls]
        if len(call_ids) != len(set(call_ids)):
            raise ValueError("tool call IDs must be unique within a response")
        return self


class ModelClientError(Exception):
    code = "MODEL_CLIENT_ERROR"
    retryable = False

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        # How long the provider asked the client to wait before
        # retrying (Retry-After), when it said so.
        self.retry_after_seconds = retry_after_seconds


class ModelConfigurationError(ModelClientError):
    code = "MODEL_CONFIGURATION_ERROR"


class ModelTimeoutError(ModelClientError):
    code = "MODEL_TIMEOUT"
    retryable = True


class ModelTransientError(ModelClientError):
    code = "MODEL_PROVIDER_UNAVAILABLE"
    retryable = True


class ModelProviderError(ModelClientError):
    code = "MODEL_PROVIDER_ERROR"


class ModelResponseError(ModelClientError):
    code = "MODEL_OUTPUT_INVALID"


class ModelClient(ABC):
    mode: str

    @abstractmethod
    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        """Generate one model response from the supplied conversation."""
