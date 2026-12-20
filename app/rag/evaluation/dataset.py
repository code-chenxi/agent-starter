"""Validated schema and loader for fixed RAG evaluation questions."""

from __future__ import annotations

from pathlib import Path
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    ValidationError,
    model_validator,
)

from app.core.bounded_json import BoundedJsonError, read_bounded_json

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_QUESTIONS_PATH = REPOSITORY_ROOT / "evaluation" / "rag_questions.json"
DEFAULT_CORPUS_PATH = REPOSITORY_ROOT / "evaluation" / "rag_corpus"

# Same bounds policy as the agent evaluation dataset: cap the file
# (the shipped questions file is about 2 KiB) and the question count
# (10 shipped) far above legitimate sizes.  Every question costs a
# retrieval pass, so an accidental runaway dataset stays bounded.
MAX_DATASET_BYTES = 1024 * 1024
MAX_DATASET_QUESTIONS = 500


class RagEvaluationDatasetError(Exception):
    pass


class RagEvaluationQuestion(BaseModel):
    # Unknown fields are rejected: a typo'd expectation field must
    # fail loudly instead of silently weakening the evaluation.
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,63}$")
    question: str = Field(min_length=2, max_length=500)
    answerable: bool
    expected_source: str | None = Field(default=None, min_length=1)
    expected_heading: str | None = Field(default=None, min_length=1)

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
    model_config = ConfigDict(extra="forbid")

    version: StrictInt = Field(ge=1)
    top_k: StrictInt = Field(default=3, ge=1, le=8)
    questions: list[RagEvaluationQuestion] = Field(
        min_length=10, max_length=MAX_DATASET_QUESTIONS
    )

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
        raw = read_bounded_json(
            dataset_path, max_bytes=MAX_DATASET_BYTES
        )
    except BoundedJsonError as exc:
        raise RagEvaluationDatasetError(
            f"cannot load RAG evaluation dataset: "
            f"{dataset_path.name} ({exc})"
        ) from exc
    except OSError as exc:
        raise RagEvaluationDatasetError(
            f"cannot load RAG evaluation dataset: {dataset_path.name}"
        ) from exc
    try:
        return RagEvaluationDataset.model_validate(raw)
    except ValidationError as exc:
        raise RagEvaluationDatasetError(
            "RAG evaluation dataset is invalid"
        ) from exc
