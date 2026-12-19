"""Deterministic retrieval metrics and report writers."""

from __future__ import annotations

import json
from pathlib import Path
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, Field

from app.rag.chunker import chunk_document, load_markdown_documents
from app.rag.evaluation.dataset import (
    DEFAULT_CORPUS_PATH,
    RagEvaluationDataset,
    load_rag_evaluation_dataset,
)
from app.rag.retriever import BM25Retriever


class RagQuestionResult(BaseModel):
    id: str
    question: str
    answerable: bool
    expected_source: str | None = None
    expected_heading: str | None = None
    returned_count: int = Field(ge=0)
    top_evidence: list[str] = Field(default_factory=list)
    top_k_hit: bool
    evidence_found: bool
    abstained: bool
    passed: bool
    latency_ms: float = Field(ge=0)


class RagEvaluationMetrics(BaseModel):
    total_questions: int = Field(ge=0)
    passed_questions: int = Field(ge=0)
    answerable_questions: int = Field(ge=0)
    unanswerable_questions: int = Field(ge=0)
    top_k_hits: int = Field(ge=0)
    top_k_hit_rate: float = Field(ge=0, le=1)
    evidence_hits: int = Field(ge=0)
    evidence_hit_rate: float = Field(ge=0, le=1)
    correct_abstentions: int = Field(ge=0)
    abstention_accuracy: float = Field(ge=0, le=1)
    average_latency_ms: float = Field(ge=0)


class RagEvaluationReport(BaseModel):
    schema_version: int = 1
    dataset_version: int
    top_k: int = Field(ge=1)
    status: Literal["passed", "failed"]
    metrics: RagEvaluationMetrics
    results: list[RagQuestionResult]


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _evidence_label(source: str, heading: str | None) -> str:
    return f"{source} :: {heading or '(no heading)'}"


def run_rag_evaluation(
    dataset: RagEvaluationDataset | None = None,
    *,
    corpus_path: str | Path = DEFAULT_CORPUS_PATH,
    min_score: float = 0.1,
) -> RagEvaluationReport:
    active_dataset = dataset or load_rag_evaluation_dataset()
    chunks = [
        chunk
        for document in load_markdown_documents(corpus_path)
        for chunk in chunk_document(document)
    ]
    retriever = BM25Retriever(chunks, min_score=min_score)
    results: list[RagQuestionResult] = []
    for question in active_dataset.questions:
        started = perf_counter()
        hits = retriever.search(
            question.question,
            top_k=active_dataset.top_k,
        )
        latency_ms = round((perf_counter() - started) * 1000, 3)
        top_evidence = [
            _evidence_label(hit.source, hit.heading) for hit in hits
        ]
        top_k_hit = bool(hits)
        evidence_found = any(
            hit.source == question.expected_source
            and hit.heading == question.expected_heading
            for hit in hits
        )
        abstained = not hits
        passed = (
            evidence_found and not abstained
            if question.answerable
            else abstained
        )
        results.append(
            RagQuestionResult(
                id=question.id,
                question=question.question,
                answerable=question.answerable,
                expected_source=question.expected_source,
                expected_heading=question.expected_heading,
                returned_count=len(hits),
                top_evidence=top_evidence,
                top_k_hit=top_k_hit,
                evidence_found=evidence_found,
                abstained=abstained,
                passed=passed,
                latency_ms=latency_ms,
            )
        )

    answerable = [result for result in results if result.answerable]
    unanswerable = [result for result in results if not result.answerable]
    top_k_hits = sum(result.top_k_hit for result in answerable)
    evidence_hits = sum(result.evidence_found for result in answerable)
    correct_abstentions = sum(
        result.abstained == (not result.answerable) for result in results
    )
    passed_questions = sum(result.passed for result in results)
    metrics = RagEvaluationMetrics(
        total_questions=len(results),
        passed_questions=passed_questions,
        answerable_questions=len(answerable),
        unanswerable_questions=len(unanswerable),
        top_k_hits=top_k_hits,
        top_k_hit_rate=_ratio(top_k_hits, len(answerable)),
        evidence_hits=evidence_hits,
        evidence_hit_rate=_ratio(evidence_hits, len(answerable)),
        correct_abstentions=correct_abstentions,
        abstention_accuracy=_ratio(correct_abstentions, len(results)),
        average_latency_ms=round(
            sum(result.latency_ms for result in results) / len(results),
            3,
        )
        if results
        else 0.0,
    )
    return RagEvaluationReport(
        dataset_version=active_dataset.version,
        top_k=active_dataset.top_k,
        status="passed" if passed_questions == len(results) else "failed",
        metrics=metrics,
        results=results,
    )


def render_rag_json(report: RagEvaluationReport) -> str:
    return json.dumps(
        report.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    ) + "\n"


def render_rag_markdown(report: RagEvaluationReport) -> str:
    metrics = report.metrics
    lines = [
        "# RAG Retrieval Evaluation",
        "",
        f"- Dataset version: {report.dataset_version}",
        f"- Top-k: {report.top_k}",
        f"- Status: **{report.status.upper()}**",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        (
            f"| Passed questions | {metrics.passed_questions}/"
            f"{metrics.total_questions} |"
        ),
        (
            f"| Top-k retrieval rate | {metrics.top_k_hits}/"
            f"{metrics.answerable_questions} ({metrics.top_k_hit_rate:.1%}) |"
        ),
        (
            f"| Expected-evidence hit rate | {metrics.evidence_hits}/"
            f"{metrics.answerable_questions} "
            f"({metrics.evidence_hit_rate:.1%}) |"
        ),
        (
            f"| Abstention accuracy | {metrics.correct_abstentions}/"
            f"{metrics.total_questions} "
            f"({metrics.abstention_accuracy:.1%}) |"
        ),
        f"| Average latency | {metrics.average_latency_ms:.3f} ms |",
        "",
        "## Questions",
        "",
        "| Question | Expected evidence | Pass | Top result |",
        "| --- | --- | --- | --- |",
    ]
    for result in report.results:
        expected = (
            f"{result.expected_source} :: {result.expected_heading}"
            if result.answerable
            else "abstain"
        )
        top = result.top_evidence[0] if result.top_evidence else "none"
        lines.append(
            f"| `{result.id}` | {expected} | "
            f"{'PASS' if result.passed else 'FAIL'} | {top} |"
        )
    return "\n".join(lines) + "\n"


def write_rag_report(
    report: RagEvaluationReport,
    *,
    json_path: str | Path | None = None,
    markdown_path: str | Path | None = None,
) -> None:
    if json_path is not None:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_rag_json(report), encoding="utf-8")
    if markdown_path is not None:
        path = Path(markdown_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_rag_markdown(report), encoding="utf-8")
