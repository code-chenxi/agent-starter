"""Fixed retrieval-quality evaluation for the local Markdown corpus."""

from app.rag.evaluation.dataset import (
    DEFAULT_CORPUS_PATH,
    DEFAULT_QUESTIONS_PATH,
    RagEvaluationDataset,
    RagEvaluationDatasetError,
    RagEvaluationQuestion,
    load_rag_evaluation_dataset,
)
from app.rag.evaluation.runner import (
    RagEvaluationMetrics,
    RagEvaluationReport,
    RagQuestionResult,
    render_rag_markdown,
    run_rag_evaluation,
    write_rag_report,
)

__all__ = [
    "DEFAULT_CORPUS_PATH",
    "DEFAULT_QUESTIONS_PATH",
    "RagEvaluationDataset",
    "RagEvaluationDatasetError",
    "RagEvaluationMetrics",
    "RagEvaluationQuestion",
    "RagEvaluationReport",
    "RagQuestionResult",
    "load_rag_evaluation_dataset",
    "render_rag_markdown",
    "run_rag_evaluation",
    "write_rag_report",
]
