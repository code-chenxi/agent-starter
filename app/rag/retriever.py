"""Deterministic BM25 retrieval with Chinese-aware tokenization."""

from __future__ import annotations

from collections import Counter
import math
import re
import unicodedata

from pydantic import BaseModel, Field

from app.rag.models import KnowledgeChunk

CJK_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
TOKEN_PATTERN = re.compile(
    r"[a-z0-9_]+|[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+"
)
ENGLISH_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "do",
        "does",
        "for",
        "from",
        "how",
        "i",
        "in",
        "is",
        "it",
        "no",
        "of",
        "on",
        "or",
        "the",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    }
)


class RetrievalHit(BaseModel):
    chunk_id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    title: str = Field(min_length=1)
    heading: str | None = None
    content: str = Field(exclude=True)
    snippet: str = Field(min_length=1)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)
    score: float = Field(ge=0)


def tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).lower()
    tokens: list[str] = []
    for match in TOKEN_PATTERN.finditer(normalized):
        value = match.group(0)
        if CJK_RUN.fullmatch(value):
            if len(value) == 1:
                tokens.append(value)
            else:
                tokens.extend(
                    value[index : index + 2]
                    for index in range(len(value) - 1)
                )
        else:
            if value not in ENGLISH_STOPWORDS:
                tokens.append(value)
    return tokens


def make_snippet(content: str, *, max_chars: int = 240) -> str:
    collapsed = " ".join(content.split())
    if len(collapsed) <= max_chars:
        return collapsed
    clipped = collapsed[:max_chars].rstrip()
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(".,;:!?，。；：！？") + "…"


class BM25Retriever:
    def __init__(
        self,
        chunks: list[KnowledgeChunk],
        *,
        k1: float = 1.5,
        b: float = 0.75,
        min_score: float = 0.1,
    ) -> None:
        if k1 < 0:
            raise ValueError("k1 must be non-negative")
        if not 0 <= b <= 1:
            raise ValueError("b must be between 0 and 1")
        if min_score < 0:
            raise ValueError("min_score must be non-negative")
        identifiers = [chunk.id for chunk in chunks]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("knowledge chunk IDs must be unique")
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        self.min_score = min_score
        self._tokens = [tokenize(chunk.content) for chunk in self.chunks]
        self._frequencies = [Counter(tokens) for tokens in self._tokens]
        self._lengths = [len(tokens) for tokens in self._tokens]
        self._average_length = (
            sum(self._lengths) / len(self._lengths) if self._lengths else 0.0
        )
        self._document_frequency: Counter[str] = Counter()
        for frequency in self._frequencies:
            self._document_frequency.update(frequency.keys())

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float | None = None,
    ) -> list[RetrievalHit]:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        query_tokens = tokenize(query)
        if not query_tokens or not self.chunks:
            return []
        threshold = self.min_score if min_score is None else min_score
        if threshold < 0:
            raise ValueError("min_score must be non-negative")
        query_frequency = Counter(query_tokens)
        total_documents = len(self.chunks)
        scored: list[tuple[float, KnowledgeChunk]] = []
        for chunk, frequency, length in zip(
            self.chunks,
            self._frequencies,
            self._lengths,
            strict=True,
        ):
            score = 0.0
            for token, query_count in query_frequency.items():
                term_frequency = frequency.get(token, 0)
                if term_frequency == 0:
                    continue
                document_frequency = self._document_frequency[token]
                inverse_document_frequency = math.log(
                    1.0
                    + (
                        total_documents - document_frequency + 0.5
                    )
                    / (document_frequency + 0.5)
                )
                length_factor = 1.0 - self.b + self.b * (
                    length / self._average_length
                )
                term_score = inverse_document_frequency * (
                    term_frequency
                    * (self.k1 + 1.0)
                    / (term_frequency + self.k1 * length_factor)
                )
                score += term_score * query_count
            if score >= threshold and score > 0:
                scored.append((score, chunk))

        scored.sort(key=lambda item: (-item[0], item[1].id))
        return [
            RetrievalHit(
                chunk_id=chunk.id,
                source=chunk.source,
                title=chunk.title,
                heading=chunk.heading,
                content=chunk.content,
                snippet=make_snippet(chunk.content),
                start_offset=chunk.start_offset,
                end_offset=chunk.end_offset,
                score=round(score, 8),
            )
            for score, chunk in scored[:top_k]
        ]
