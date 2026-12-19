"""Minimal local Markdown retrieval for grounded answers."""

from app.rag.chunker import (
    KnowledgeSourceError,
    chunk_document,
    index_markdown_directory,
    load_markdown_documents,
)
from app.rag.models import (
    Citation,
    KnowledgeChunk,
    KnowledgeQueryRequest,
    KnowledgeStatus,
    MarkdownDocument,
    RagQueryResult,
)
from app.rag.retriever import (
    BM25Retriever,
    RetrievalHit,
    make_snippet,
    tokenize,
)
from app.rag.service import (
    KnowledgeBaseEmptyError,
    KnowledgeUnavailableError,
    RagError,
    RagService,
)

__all__ = [
    "BM25Retriever",
    "Citation",
    "KnowledgeBaseEmptyError",
    "KnowledgeChunk",
    "KnowledgeQueryRequest",
    "KnowledgeSourceError",
    "KnowledgeStatus",
    "KnowledgeUnavailableError",
    "MarkdownDocument",
    "RagError",
    "RagQueryResult",
    "RagService",
    "RetrievalHit",
    "chunk_document",
    "index_markdown_directory",
    "load_markdown_documents",
    "make_snippet",
    "tokenize",
]
