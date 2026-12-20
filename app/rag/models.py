"""Typed knowledge source and chunk contracts."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.base import ModelUsage


class MarkdownDocument(BaseModel):
    source: str = Field(min_length=1)
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)


class KnowledgeChunk(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    source: str = Field(min_length=1)
    title: str = Field(min_length=1)
    heading: str | None = None
    content: str = Field(min_length=1)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_offsets(self) -> "KnowledgeChunk":
        if self.end_offset <= self.start_offset:
            raise ValueError("chunk end offset must follow its start offset")
        return self


class KnowledgeQueryRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=1000,
        description="Question to answer from the knowledge "
        "base (1-1000 characters, must not be blank).",
    )
    top_k: int = Field(
        default=4,
        ge=1,
        le=8,
        description="Number of chunks to retrieve (1-8, "
        "default 4).",
    )

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must not be blank")
        return value


class Citation(BaseModel):
    ref: str = Field(pattern=r"^S[1-9][0-9]*$")
    chunk_id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    title: str = Field(min_length=1)
    heading: str | None = None
    snippet: str = Field(min_length=1)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)
    score: float = Field(ge=0)


class RagQueryResult(BaseModel):
    question: str
    status: Literal["answered", "insufficient_evidence"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    retrieved_count: int = Field(ge=0)
    model_calls: int = Field(ge=0)
    usage: ModelUsage


class KnowledgeStatus(BaseModel):
    status: Literal["ready", "empty", "unavailable"]
    documents: int = Field(ge=0)
    chunks: int = Field(ge=0)
    retriever: Literal["bm25"] = "bm25"
    min_score: float = Field(ge=0)
