"""Validated schema and loader for fixed evaluation tasks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, ValidationError, model_validator

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parents[2] / "evaluation" / "tasks.json"
)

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
    name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)


class ExpectedOutcome(BaseModel):
    status: ExpectedStatus
    error_code: str | None = None
    result_contains: str | None = None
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
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,63}$")
    category: EvaluationCategory
    scenario: EvaluationScenario = "normal"
    input: str = Field(min_length=1, max_length=500)
    expected: ExpectedOutcome


class EvaluationDataset(BaseModel):
    version: int = Field(ge=1)
    tasks: list[EvaluationTask] = Field(min_length=20)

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
        raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EvaluationDatasetError(
            f"cannot load evaluation dataset: {dataset_path}"
        ) from exc
    try:
        return EvaluationDataset.model_validate(raw)
    except ValidationError as exc:
        raise EvaluationDatasetError("evaluation dataset is invalid") from exc
