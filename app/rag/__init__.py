"""Minimal local Markdown retrieval for grounded answers."""

from app.rag.chunker import (
    KnowledgeSourceError,
    chunk_document,
    index_markdown_directory,
    load_markdown_documents,
)
from app.rag.models import KnowledgeChunk, MarkdownDocument
from app.rag.retriever import (
    BM25Retriever,
    RetrievalHit,
    make_snippet,
    tokenize,
)

__all__ = [
    "BM25Retriever",
    "KnowledgeChunk",
    "KnowledgeSourceError",
    "MarkdownDocument",
    "RetrievalHit",
    "chunk_document",
    "index_markdown_directory",
    "load_markdown_documents",
    "make_snippet",
    "tokenize",
]
