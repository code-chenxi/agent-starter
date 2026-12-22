"""Validated schema for the repository-managed workbench progress file."""

from __future__ import annotations

from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ProgressStatus = Literal["completed", "in_progress", "pending", "blocked"]


class ProjectInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    repository: str = Field(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    tagline: str = Field(min_length=1, max_length=240)
    updated: date
    branch: str = Field(default="main", pattern=r"^[A-Za-z0-9._/-]+$")
    # Current full-suite result for the summary card. Kept separate
    # from per-week tests_passed, which are historical records.
    latest_tests_passed: int | None = Field(default=None, ge=0)


class TaskProgress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^W\d{2}-T\d{2}$")
    title: str = Field(min_length=1, max_length=160)
    status: ProgressStatus
    issue: int | None = Field(default=None, ge=1)
    pr: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def completed_tasks_have_an_issue(self) -> Self:
        if self.status == "completed" and self.issue is None:
            raise ValueError("completed tasks require an issue number")
        return self


class WeekProgress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    number: int = Field(ge=1, le=12)
    title: str = Field(min_length=1, max_length=100)
    period: str = Field(min_length=1, max_length=80)
    status: ProgressStatus
    summary: str = Field(min_length=1, max_length=220)
    tests_passed: int = Field(ge=0)
    test_note: str | None = Field(default=None, max_length=180)
    doc: str = Field(pattern=r"^docs/weekly/WEEK(?:1[0-2]|[1-9])\.md$")
    milestone: int | None = Field(default=None, ge=1)
    tasks: list[TaskProgress] = Field(min_length=1, max_length=12)

    @field_validator("period")
    @classmethod
    def period_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("period must not be blank")
        return value.strip()

    @model_validator(mode="after")
    def validate_week_tasks(self) -> Self:
        prefix = f"W{self.number:02d}-"
        task_ids = [task.id for task in self.tasks]
        if any(not task_id.startswith(prefix) for task_id in task_ids):
            raise ValueError(f"all tasks in week {self.number} must use {prefix}")
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("task IDs must be unique within a week")
        if self.status == "completed" and any(
            task.status != "completed" for task in self.tasks
        ):
            raise ValueError("completed weeks cannot contain unfinished tasks")
        return self


class WorkbenchData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project: ProjectInfo
    weeks: list[WeekProgress] = Field(min_length=12, max_length=12)

    @model_validator(mode="after")
    def validate_complete_plan(self) -> Self:
        if [week.number for week in self.weeks] != list(range(1, 13)):
            raise ValueError("weeks must be ordered exactly from 1 through 12")
        all_task_ids = [
            task.id for week in self.weeks for task in week.tasks
        ]
        if len(all_task_ids) != len(set(all_task_ids)):
            raise ValueError("task IDs must be unique across the plan")
        return self
