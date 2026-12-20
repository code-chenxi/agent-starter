"""Derive durable task traces, failure classes, and cost estimates."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.base import ModelUsage
from app.persistence import AgentTaskRecord

FailureClass = Literal[
    "none",
    "in_progress",
    "approval_required",
    "model_timeout",
    "model_provider",
    "model_output",
    "tool_timeout",
    "tool_failure",
    "approval_rejected",
    "client_disconnected",
    "service_shutdown",
    "persistence",
    "step_limit",
    "internal",
    "unknown",
]


@dataclass(frozen=True, slots=True)
class CostPolicy:
    prompt_per_million: float
    completion_per_million: float

    def __post_init__(self) -> None:
        for name, value in (
            ("prompt_per_million", self.prompt_per_million),
            ("completion_per_million", self.completion_per_million),
        ):
            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    f"{name} must be a finite non-negative number"
                )


class CostEstimate(BaseModel):
    # ge=0 alone accepts +inf, which model_dump(mode="json")
    # renders as the non-standard JSON literal Infinity in the
    # trace response.  Match the evaluation report rule from
    # #269: rates and costs must be finite numbers.
    model_config = ConfigDict(allow_inf_nan=False)

    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    prompt_per_million: float = Field(ge=0)
    completion_per_million: float = Field(ge=0)
    estimated_cost_usd: float = Field(ge=0)


class TraceEvent(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    kind: Literal["lifecycle", "model", "tool"]
    name: str
    status: str
    timestamp: datetime | None = None
    duration_ms: float | None = Field(default=None, ge=0)
    step: int | None = Field(default=None, ge=1)
    tool: str | None = None
    tool_call_id: str | None = None
    error_code: str | None = None
    details: dict[str, str | int | bool | list[str]] = Field(default_factory=dict)


class TaskTrace(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    task_id: str
    conversation_id: str
    request_id: str
    status: str
    failure_class: FailureClass
    failure_code: str | None = None
    failure_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
    total_duration_ms: float = Field(ge=0)
    model_calls: int = Field(ge=0)
    usage: ModelUsage
    cost: CostEstimate
    events: list[TraceEvent]


def _cost_term(tokens: int, per_million: float) -> float:
    if tokens == 0 or per_million == 0:
        return 0.0
    # Scale to millions before multiplying: tokens * per_million
    # can overflow to inf even when the true cost is finite
    # (10 tokens at 1e308 per million costs a finite 1e303).
    return (tokens / 1_000_000) * per_million


def calculate_estimated_cost(
    usage: ModelUsage,
    policy: CostPolicy,
) -> float:
    try:
        total = _cost_term(
            usage.prompt_tokens, policy.prompt_per_million
        ) + _cost_term(
            usage.completion_tokens, policy.completion_per_million
        )
    except OverflowError:
        # A huge stored token count overflows int-to-float
        # conversion; classify it like any other out-of-range
        # cost instead of leaking a bare OverflowError.
        total = math.inf
    if not math.isfinite(total):
        # Finite but absurd pricing can still overflow the float
        # range; fail loudly instead of reporting an inf cost
        # (same rule as evaluation calculate_cost, #269).
        raise ValueError(
            "estimated cost is outside the finite float range; "
            "check the per-million pricing"
        )
    return round(total, 12)


def classify_failure(status: str, error_code: str | None) -> FailureClass:
    if status == "completed":
        return "none"
    if status == "awaiting_approval":
        return "approval_required"
    if status in {"pending", "running"}:
        return "in_progress"

    mappings: dict[str, FailureClass] = {
        "MODEL_TIMEOUT": "model_timeout",
        "MODEL_PROVIDER_UNAVAILABLE": "model_provider",
        "MODEL_PROVIDER_ERROR": "model_provider",
        "MODEL_OUTPUT_INVALID": "model_output",
        "MODEL_OUTPUT_TRUNCATED": "model_output",
        "MODEL_CONTENT_FILTERED": "model_output",
        "MODEL_RESPONSE_TOO_LARGE": "model_output",
        "TOOL_TIMEOUT": "tool_timeout",
        "TOOL_OPERATION_OUTCOME_UNKNOWN": "tool_timeout",
        "TOOL_NOT_FOUND": "tool_failure",
        "TOOL_NOT_ALLOWED": "tool_failure",
        "TOOL_ARGUMENTS_INVALID": "tool_failure",
        "TOOL_ARGUMENTS_TOO_LARGE": "tool_failure",
        "TOOL_EXECUTION_FAILED": "tool_failure",
        "TOOL_APPROVAL_REJECTED": "approval_rejected",
        "CLIENT_DISCONNECTED": "client_disconnected",
        "SERVICE_SHUTTING_DOWN": "service_shutdown",
        "PERSISTENCE_ERROR": "persistence",
        "AGENT_MAX_STEPS_EXCEEDED": "step_limit",
        "INTERNAL_ERROR": "internal",
    }
    return mappings.get(error_code or "", "unknown")


def _duration_ms(
    started_at: datetime | None,
    finished_at: datetime | None,
) -> float | None:
    if started_at is None or finished_at is None:
        return None
    return round(max(0.0, (finished_at - started_at).total_seconds() * 1000), 3)


def build_task_trace(
    task: AgentTaskRecord,
    cost_policy: CostPolicy,
) -> TaskTrace:
    usage = ModelUsage.model_validate(task.usage or {})
    terminal_at = task.finished_at or task.updated_at
    events = [
        TraceEvent(
            kind="lifecycle",
            name="task.created",
            status="created",
            timestamp=task.created_at,
        )
    ]
    if task.started_at is not None:
        events.append(
            TraceEvent(
                kind="lifecycle",
                name="execution.started",
                status="running",
                timestamp=task.started_at,
            )
        )
    for call_number in range(1, task.model_calls + 1):
        events.append(
            TraceEvent(
                kind="model",
                name="model.call",
                status="recorded",
                details={"call": call_number},
            )
        )
    for index, step in enumerate(task.steps, start=1):
        error_code = step.get("error_code")
        tool = step.get("tool")
        result = step.get("result")
        events.append(
            TraceEvent(
                kind="tool",
                name=f"tool.{tool or 'unknown'}",
                status=str(step.get("status", "unknown")),
                duration_ms=step.get("duration_ms"),
                step=int(step.get("step", index)),
                tool=str(tool) if tool is not None else None,
                tool_call_id=(
                    str(step["tool_call_id"])
                    if step.get("tool_call_id") is not None
                    else None
                ),
                error_code=str(error_code) if error_code is not None else None,
                details={
                    "argument_keys": sorted(
                        str(key)
                        for key in step.get("arguments", {}).keys()
                    ),
                    "result_present": result is not None,
                },
            )
        )

    if task.status == "completed":
        terminal_name = "task.completed"
    elif task.status == "failed":
        terminal_name = "task.failed"
    elif task.status == "awaiting_approval":
        terminal_name = "approval.requested"
    else:
        terminal_name = "execution.running"
    events.append(
        TraceEvent(
            kind="lifecycle",
            name=terminal_name,
            status=task.status,
            timestamp=terminal_at,
            error_code=task.error_code,
        )
    )

    return TaskTrace(
        task_id=task.id,
        conversation_id=task.conversation_id,
        request_id=task.request_id,
        status=task.status,
        failure_class=classify_failure(task.status, task.error_code),
        failure_code=task.error_code,
        failure_message=task.error_message,
        created_at=task.created_at,
        started_at=task.started_at,
        finished_at=task.finished_at,
        total_duration_ms=(
            _duration_ms(task.created_at, terminal_at) or 0.0
        ),
        model_calls=task.model_calls,
        usage=usage,
        cost=CostEstimate(
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            prompt_per_million=cost_policy.prompt_per_million,
            completion_per_million=cost_policy.completion_per_million,
            estimated_cost_usd=calculate_estimated_cost(usage, cost_policy),
        ),
        events=events,
    )
