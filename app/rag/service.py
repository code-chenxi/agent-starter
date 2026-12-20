"""Grounded answer generation over the local BM25 knowledge index."""

from __future__ import annotations

import re
from pathlib import Path

from pydantic import ValidationError

from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
)
from app.rag.chunker import (
    KnowledgeSourceError,
    chunk_document,
    load_markdown_documents,
)
from app.rag.models import (
    Citation,
    KnowledgeStatus,
    RagQueryResult,
)
from app.rag.retriever import BM25Retriever, RetrievalHit

CITATION_MARKER = re.compile(r"\[S([1-9][0-9]*)\]")
SYSTEM_PROMPT = (
    "Answer the question using only the numbered sources below. Cite every "
    "supporting statement with [S1], [S2], and so on. If the sources do not "
    "contain the answer, say that the knowledge base does not provide enough "
    "evidence. Never invent sources or cite a reference that is not provided."
)


class RagError(Exception):
    pass


class KnowledgeBaseEmptyError(RagError):
    pass


class KnowledgeUnavailableError(RagError):
    pass


def _citation_from_hit(ref: str, hit: RetrievalHit) -> Citation:
    return Citation(
        ref=ref,
        chunk_id=hit.chunk_id,
        source=hit.source,
        title=hit.title,
        heading=hit.heading,
        snippet=hit.snippet,
        start_offset=hit.start_offset,
        end_offset=hit.end_offset,
        score=hit.score,
    )


INSUFFICIENT_EVIDENCE_ANSWER = (
    "The indexed knowledge does not provide enough evidence "
    "to answer this question."
)
REFUSAL_MARKERS = (
    "does not provide enough evidence",
    "do not provide enough evidence",
    "not enough evidence",
    "insufficient evidence",
    "do not contain the answer",
    "does not contain the answer",
    "没有足够证据",
    "证据不足",
)
CONTEXT_BUDGET_CHARS = 5000
SOURCE_BUDGET_CHARS = 1200
# Cap for the "[S<n>] source > heading" label charged against the
# context budget.  Headings and source paths are author-controlled and
# unbounded; without a cap one overlong heading can exceed the whole
# budget and starve every source's content.  Only the prompt label is
# truncated -- citation metadata stays exact.
HEADER_BUDGET_CHARS = 240


def _truncate_label(label: str, budget: int = HEADER_BUDGET_CHARS) -> str:
    if len(label) <= budget:
        return label
    return label[: budget - 1].rstrip() + "…"


def _ground_answer(
    answer: str,
    citations: list[Citation],
) -> tuple[str, list[Citation]] | None:
    """Return the grounded answer, or None if it is not grounded.

    Only citations to sources that were actually sent to the model are
    valid.  An explicit insufficient-evidence refusal, or an answer
    with no valid citation, is not grounded and must not be dressed up
    with a forced citation.
    """
    lowered = answer.lower()
    if any(marker in lowered for marker in REFUSAL_MARKERS):
        return None
    by_ref = {citation.ref: citation for citation in citations}
    cleaned = CITATION_MARKER.sub(
        lambda match: match.group(0)
        if f"S{match.group(1)}" in by_ref
        else "",
        answer,
    ).strip()
    referenced: list[str] = []
    for match in CITATION_MARKER.finditer(cleaned):
        ref = f"S{match.group(1)}"
        if ref in by_ref and ref not in referenced:
            referenced.append(ref)
    if not referenced:
        return None
    return cleaned, [by_ref[ref] for ref in referenced]


class RagService:
    def __init__(
        self,
        knowledge_dir: str | Path,
        model_client: ModelClient,
        *,
        chunk_size: int = 800,
        overlap: int = 100,
        min_score: float = 0.1,
    ) -> None:
        self.knowledge_dir = Path(knowledge_dir)
        self.model_client = model_client
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_score = min_score

    def _load_index(self) -> tuple[int, list, BM25Retriever]:
        if not self.knowledge_dir.exists() or not self.knowledge_dir.is_dir():
            return 0, [], BM25Retriever([], min_score=self.min_score)
        try:
            documents = load_markdown_documents(self.knowledge_dir)
        except KnowledgeSourceError as exc:
            raise KnowledgeUnavailableError(
                "knowledge documents are unavailable"
            ) from exc
        chunks = [
            chunk
            for document in documents
            for chunk in chunk_document(
                document,
                chunk_size=self.chunk_size,
                overlap=self.overlap,
            )
        ]
        return len(documents), chunks, BM25Retriever(
            chunks,
            min_score=self.min_score,
        )

    def status(self) -> KnowledgeStatus:
        try:
            documents, chunks, _ = self._load_index()
        except KnowledgeUnavailableError:
            return KnowledgeStatus(
                status="unavailable",
                documents=0,
                chunks=0,
                min_score=self.min_score,
            )
        return KnowledgeStatus(
            status="ready" if chunks else "empty",
            documents=documents,
            chunks=len(chunks),
            min_score=self.min_score,
        )

    @staticmethod
    def _select_context(
        hits: list[RetrievalHit],
    ) -> tuple[list[Citation], str]:
        """Number only the sources that fit the context budget.

        Citations are built for exactly the sources placed in the
        prompt, so the model can never validly cite a source it did
        not see.
        """
        citations: list[Citation] = []
        source_blocks: list[str] = []
        used = 0
        for hit in hits:
            ref = f"S{len(citations) + 1}"
            citation = _citation_from_hit(ref, hit)
            heading = f" > {citation.heading}" if citation.heading else ""
            label = _truncate_label(f"{citation.source}{heading}")
            header = f"[{ref}] {label}\n"
            separator = 2 if source_blocks else 0
            remaining = (
                CONTEXT_BUDGET_CHARS - used - separator - len(header)
            )
            if remaining <= 0:
                break
            content = hit.content[: min(SOURCE_BUDGET_CHARS, remaining)]
            if not content:
                break
            citations.append(citation)
            source_blocks.append(f"{header}{content}")
            used += separator + len(header) + len(content)
        return citations, "\n\n".join(source_blocks)

    @staticmethod
    def _messages(question: str, context: str) -> list[Message]:
        return [
            Message(role="system", content=SYSTEM_PROMPT),
            Message(
                role="user",
                content=f"Sources:\n{context}\n\nQuestion:\n{question}",
            ),
        ]

    async def query(self, question: str, *, top_k: int = 4) -> RagQueryResult:
        documents, chunks, retriever = self._load_index()
        del documents
        if not chunks:
            raise KnowledgeBaseEmptyError("knowledge base has no documents")
        hits = retriever.search(question, top_k=top_k)
        if not hits:
            return RagQueryResult(
                question=question,
                status="insufficient_evidence",
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=0,
                model_calls=0,
                usage=ModelUsage(),
            )

        citations, context = self._select_context(hits)
        if not citations:
            # Retrieval matched but nothing fit the context budget.
            # Abstain instead of indexing citations[0] in mock mode
            # or prompting a real model with an empty context.
            return RagQueryResult(
                question=question,
                status="insufficient_evidence",
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=len(hits),
                model_calls=0,
                usage=ModelUsage(),
            )
        if self.model_client.mode == "mock":
            top_hit, top_citation = hits[0], citations[0]
            answer = f"{top_hit.snippet} [{top_citation.ref}]"
            return RagQueryResult(
                question=question,
                status="answered",
                answer=answer,
                citations=[top_citation],
                retrieved_count=len(hits),
                model_calls=0,
                usage=ModelUsage(),
            )

        try:
            response = ModelResponse.model_validate(
                await self.model_client.generate(
                    self._messages(question, context),
                    tools=[],
                )
            )
        except ValidationError as exc:
            raise ModelResponseError("model response validation failed") from exc
        if response.content is None or not response.content.strip():
            raise ModelResponseError("RAG model response did not contain an answer")
        grounded = _ground_answer(response.content, citations)
        if grounded is None:
            return RagQueryResult(
                question=question,
                status="insufficient_evidence",
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=len(hits),
                model_calls=1,
                usage=response.usage,
            )
        answer, used_citations = grounded
        return RagQueryResult(
            question=question,
            status="answered",
            answer=answer,
            citations=used_citations,
            retrieved_count=len(hits),
            model_calls=1,
            usage=response.usage,
        )
