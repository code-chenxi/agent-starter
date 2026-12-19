"""Validated schema and loader for fixed RAG evaluation questions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Self

from pydantic import BaseModel, Field, ValidationError, model_validator

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_QUESTIONS_PATH = REPOSITORY_ROOT / "evaluation" / "rag_questions.json"
DEFAULT_CORPUS_PATH = REPOSITORY_ROOT / "evaluation" / "rag_corpus"


class RagEvaluationDatasetError(Exception):
    pass


class RagEvaluationQuestion(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,63}$")
    question: str = Field(min_length=2, max_length=500)
    answerable: bool
    expected_source: str | None = None
    expected_heading: str | None = None

    @model_validator(mode="after")
    def validate_expectation(self) -> Self:
        if self.answerable and (
            not self.expected_source or not self.expected_heading
        ):
            raise ValueError(
                "answerable questions require expected_source and expected_heading"
            )
        return self


class RagEvaluationDataset(BaseModel):
    version: int = Field(ge=1)
    top_k: int = Field(default=3, ge=1, le=8)
    questions: list[RagEvaluationQuestion] = Field(min_length=10)

    @model_validator(mode="after")
    def validate_unique_ids(self) -> Self:
        identifiers = [question.id for question in self.questions]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("RAG evaluation question IDs must be unique")
        return self


def load_rag_evaluation_dataset(
    path: str | Path = DEFAULT_QUESTIONS_PATH,
) -> RagEvaluationDataset:
    dataset_path = Path(path)
    try:
        raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RagEvaluationDatasetError(
            f"cannot load RAG evaluation dataset: {dataset_path.name}"
        ) from exc
    try:
        return RagEvaluationDataset.model_validate(raw)
    except ValidationError as exc:
        raise RagEvaluationDatasetError(
            "RAG evaluation dataset is invalid"
        ) from exc
