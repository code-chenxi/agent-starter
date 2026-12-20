"""Minimal local Markdown retrieval for grounded answers."""

from app.rag.chunker import (
    MAX_KNOWLEDGE_DOCUMENTS,
    MAX_KNOWLEDGE_DOCUMENT_BYTES,
    KnowledgeSourceError,
    chunk_document,
    index_markdown_directory,
    knowledge_corpus_signature,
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
from app.rag.evaluation import (
    RagEvaluationDataset,
    RagEvaluationReport,
    load_rag_evaluation_dataset,
    run_rag_evaluation,
)

__all__ = [
    "MAX_KNOWLEDGE_DOCUMENTS",
    "MAX_KNOWLEDGE_DOCUMENT_BYTES",
    "BM25Retriever",
    "Citation",
    "KnowledgeBaseEmptyError",
    "KnowledgeChunk",
    "KnowledgeQueryRequest",
    "KnowledgeSourceError",
    "KnowledgeStatus",
    "KnowledgeUnavailableError",
    "MarkdownDocument",
    "RagEvaluationDataset",
    "RagEvaluationReport",
    "RagError",
    "RagQueryResult",
    "RagService",
    "RetrievalHit",
    "chunk_document",
    "index_markdown_directory",
    "knowledge_corpus_signature",
    "load_markdown_documents",
    "load_rag_evaluation_dataset",
    "make_snippet",
    "run_rag_evaluation",
    "tokenize",
]
