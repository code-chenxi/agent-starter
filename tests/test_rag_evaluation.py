import json

import pytest
from pydantic import ValidationError

from app.rag.evaluation import (
    RagEvaluationDataset,
    RagEvaluationDatasetError,
    load_rag_evaluation_dataset,
)
from app.rag.evaluation.__main__ import main
from app.rag.evaluation.runner import (
    render_rag_json,
    render_rag_markdown,
    run_rag_evaluation,
    write_rag_report,
)


def test_fixed_rag_dataset_has_answerable_and_unanswerable_coverage():
    dataset = load_rag_evaluation_dataset()

    assert dataset.version == 1
    assert dataset.top_k == 3
    assert len(dataset.questions) == 10
    assert sum(question.answerable for question in dataset.questions) == 8
    assert sum(not question.answerable for question in dataset.questions) == 2
    assert any(
        "\u4e00" <= character <= "\u9fff"
        for question in dataset.questions
        for character in question.question
    )


def test_fixed_rag_suite_passes_all_retrieval_and_abstention_checks():
    report = run_rag_evaluation()

    assert report.status == "passed"
    assert report.metrics.total_questions == 10
    assert report.metrics.passed_questions == 10
    assert report.metrics.top_k_hits == 8
    assert report.metrics.top_k_hit_rate == 1.0
    assert report.metrics.evidence_hits == 8
    assert report.metrics.evidence_hit_rate == 1.0
    assert report.metrics.correct_abstentions == 10
    assert report.metrics.abstention_accuracy == 1.0
    assert all(result.passed for result in report.results)
    assert all(
        result.abstained
        for result in report.results
        if not result.answerable
    )


def test_dataset_rejects_duplicates_and_incomplete_evidence(tmp_path):
    payload = json.loads(load_rag_evaluation_dataset().model_dump_json())
    payload["questions"][1]["id"] = payload["questions"][0]["id"]
    with pytest.raises(ValidationError, match="unique"):
        RagEvaluationDataset.model_validate(payload)

    payload = json.loads(load_rag_evaluation_dataset().model_dump_json())
    payload["questions"][0].pop("expected_heading")
    with pytest.raises(ValidationError, match="expected_source"):
        RagEvaluationDataset.model_validate(payload)

    bad = tmp_path / "bad.json"
    bad.write_text("{broken", encoding="utf-8")
    with pytest.raises(RagEvaluationDatasetError, match="cannot load"):
        load_rag_evaluation_dataset(bad)


def test_report_rendering_and_output_files(tmp_path):
    report = run_rag_evaluation()
    json_path = tmp_path / "rag.json"
    markdown_path = tmp_path / "rag.md"

    write_rag_report(
        report,
        json_path=json_path,
        markdown_path=markdown_path,
    )

    json_payload = json.loads(render_rag_json(report))
    markdown = render_rag_markdown(report)
    assert json_payload["status"] == "passed"
    assert json_payload["metrics"]["evidence_hit_rate"] == 1.0
    assert "# RAG Retrieval Evaluation" in markdown
    assert "| Passed questions | 10/10 |" in markdown
    assert json.loads(json_path.read_text(encoding="utf-8")) == json_payload
    assert markdown_path.read_text(encoding="utf-8") == markdown


def test_cli_writes_reports_and_returns_success(tmp_path, capfd):
    json_path = tmp_path / "rag.json"
    markdown_path = tmp_path / "rag.md"

    exit_code = main(
        [
            "--json-output",
            str(json_path),
            "--markdown-output",
            str(markdown_path),
        ]
    )

    output = capfd.readouterr().out
    assert exit_code == 0
    assert json.loads(json_path.read_text(encoding="utf-8"))["status"] == "passed"
    assert markdown_path.exists()
    assert "10/10" in output
