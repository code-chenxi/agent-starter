"""Typed knowledge source and chunk contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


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
