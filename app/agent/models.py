"""Serializable contracts for multi-step Agent execution."""

from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.models.base import ModelUsage

StepStatus = Literal[
    "completed",
    "failed",
    "rejected",
    "pending_approval",
    "cancelled",
]
StopReason = Literal[
    "completed",
    "max_steps",
    "approval_required",
    "cancelled",
    "model_error",
]
EventType = Literal[
    "status",
    "tool_call",
    "tool_result",
    "token",
    "error",
    "done",
]


class AgentEvent(BaseModel):
    type: EventType
    data: dict[str, Any] = Field(default_factory=dict)


class ToolExecutionStep(BaseModel):
    step: int = Field(ge=1)
    tool_call_id: str = Field(min_length=1, max_length=128)
    tool: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: StepStatus
    result: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    duration_ms: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_status_fields(self) -> Self:
        if self.status == "completed":
            if self.result is None:
                raise ValueError("completed steps require a result")
            if self.error_code is not None:
                raise ValueError("completed steps cannot include an error code")
        elif not self.error_code:
            raise ValueError("non-completed steps require an error code")
        return self


class AgentRunResult(BaseModel):
    request_id: str = Field(default="", max_length=64)
    content: str | None = None
    steps: list[ToolExecutionStep] = Field(default_factory=list)
    model_calls: int = Field(default=0, ge=0)
    truncated_tool_calls: int = Field(default=0, ge=0)
    # Kept calls recorded as cancelled because an earlier call in the
    # same turn paused the run for human approval.
    dropped_tool_calls: int = Field(default=0, ge=0)
    usage: ModelUsage = Field(default_factory=ModelUsage)
    stopped_reason: StopReason = "completed"

    @model_validator(mode="after")
    def validate_completion(self) -> Self:
        if self.stopped_reason == "completed":
            if self.content is None or not self.content.strip():
                raise ValueError("completed runs require non-empty content")
        return self

    @property
    def tool_names(self) -> list[str]:
        return [step.tool for step in self.steps]
