"""Validated schema and loader for fixed evaluation tasks."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    ValidationError,
    model_validator,
)

from app.core.bounded_json import BoundedJsonError, read_bounded_json

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parents[2] / "evaluation" / "tasks.json"
)

# The runner executes an agent run per task, so dataset size is a
# cost bound, not just a memory bound: cap both the file (the shipped
# dataset is under 9 KiB) and the task count (25 shipped) far above
# legitimate sizes but far below an accidental runaway.
MAX_DATASET_BYTES = 1024 * 1024
MAX_DATASET_TASKS = 500

EvaluationCategory = Literal[
    "simple",
    "tool_selection",
    "multi_step",
    "approval",
    "anomalous",
    "failure",
]
EvaluationScenario = Literal[
    "normal",
    "unknown_tool",
    "model_timeout",
    "model_transient",
    "invalid_model_output",
]
ExpectedStatus = Literal["completed", "approval_required", "error"]


class EvaluationDatasetError(Exception):
    pass


class ExpectedToolCall(BaseModel):
    # Unknown fields are rejected everywhere in the dataset: a
    # typo'd expectation field must fail loudly instead of silently
    # weakening the evaluation.
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=128)
    arguments: dict[str, Any] = Field(default_factory=dict)


class ExpectedOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ExpectedStatus
    error_code: str | None = Field(default=None, min_length=1)
    # An empty result_contains matches every result, which would make
    # a completed expectation vacuous; result_equals="" stays allowed
    # because exact-empty is a meaningful expectation.
    result_contains: str | None = Field(default=None, min_length=1)
    result_equals: str | None = None
    tools: list[ExpectedToolCall] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_expectation(self) -> Self:
        if self.status == "error" and not self.error_code:
            raise ValueError("error expectations require error_code")
        if (
            self.status == "completed"
            and self.result_contains is None
            and self.result_equals is None
        ):
            raise ValueError(
                "completed expectations require result_contains or result_equals"
            )
        if self.status == "approval_required" and not self.tools:
            raise ValueError(
                "approval expectations require the pending tool call"
            )
        return self


class EvaluationTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,63}$")
    category: EvaluationCategory
    scenario: EvaluationScenario = "normal"
    input: str = Field(min_length=1, max_length=500)
    expected: ExpectedOutcome


class EvaluationDataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: StrictInt = Field(ge=1)
    tasks: list[EvaluationTask] = Field(
        min_length=20, max_length=MAX_DATASET_TASKS
    )

    @model_validator(mode="after")
    def validate_unique_ids(self) -> Self:
        identifiers = [task.id for task in self.tasks]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("evaluation task IDs must be unique")
        return self


def load_evaluation_dataset(
    path: str | Path = DEFAULT_DATASET_PATH,
) -> EvaluationDataset:
    dataset_path = Path(path)
    try:
        raw = read_bounded_json(
            dataset_path, max_bytes=MAX_DATASET_BYTES
        )
    except BoundedJsonError as exc:
        raise EvaluationDatasetError(
            f"cannot load evaluation dataset: {dataset_path} ({exc})"
        ) from exc
    except OSError as exc:
        raise EvaluationDatasetError(
            f"cannot load evaluation dataset: {dataset_path}"
        ) from exc
    try:
        return EvaluationDataset.model_validate(raw)
    except ValidationError as exc:
        raise EvaluationDatasetError("evaluation dataset is invalid") from exc
