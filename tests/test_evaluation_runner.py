import asyncio
import json

from app.evaluation.__main__ import main
from app.evaluation.runner import (
    EvaluationPricing,
    TaskEvaluationResult,
    calculate_cost,
    render_json,
    render_markdown,
    run_evaluation,
    summarize_results,
    write_report,
)
from app.models.base import ModelUsage


def test_fixed_suite_passes_all_expected_outcomes():
    report = asyncio.run(run_evaluation())

    assert len(report.results) == 25
    assert report.metrics.total_tasks == 25
    assert report.metrics.passed_tasks == 25
    assert report.metrics.failed_tasks == 0
    assert report.metrics.task_success_rate == 1.0
    assert report.metrics.tool_selection_accuracy == 1.0
    assert report.metrics.argument_accuracy == 1.0
    assert report.metrics.exception_tasks == 10
    assert report.metrics.exception_pass_rate == 1.0
    assert all(result.passed for result in report.results)


def test_failure_scenarios_are_fully_exercised():
    report = asyncio.run(run_evaluation())
    failures = {
        result.scenario: result
        for result in report.results
        if result.scenario != "normal"
    }

    assert failures["unknown_tool"].actual_error_code == "TOOL_NOT_FOUND"
    assert failures["model_timeout"].actual_error_code == "MODEL_TIMEOUT"
    assert (
        failures["model_transient"].actual_error_code
        == "MODEL_PROVIDER_UNAVAILABLE"
    )
    assert (
        failures["invalid_model_output"].actual_error_code
        == "MODEL_OUTPUT_INVALID"
    )


def test_cost_uses_configurable_per_million_token_rates():
    usage = ModelUsage(prompt_tokens=1_000_000, completion_tokens=500_000)
    pricing = EvaluationPricing(
        prompt_per_million=0.25,
        completion_per_million=2.0,
    )

    assert calculate_cost(usage, pricing) == 1.25


def test_summary_uses_task_and_exception_denominators():
    checks = {
        "input": "test",
        "status_match": True,
        "error_code_match": True,
        "arguments_match": True,
        "result_match": True,
        "expected_status": "completed",
        "actual_status": "completed",
        "latency_ms": 2.0,
        "usage": ModelUsage(prompt_tokens=10, completion_tokens=5),
        "cost_usd": 0.001,
    }
    results = [
        TaskEvaluationResult(
            id="simple-ok",
            category="simple",
            scenario="normal",
            passed=True,
            tool_selection_match=True,
            expected_tools=[],
            actual_tools=[],
            **checks,
        ),
        TaskEvaluationResult(
            id="tool-ok",
            category="tool_selection",
            scenario="normal",
            passed=True,
            tool_selection_match=True,
            expected_tools=["calculator"],
            actual_tools=[],
            **{**checks, "latency_ms": 4.0, "cost_usd": 0.003},
        ),
        TaskEvaluationResult(
            id="timeout-fail",
            category="failure",
            scenario="model_timeout",
            passed=False,
            tool_selection_match=True,
            expected_tools=[],
            actual_tools=[],
            expected_status="error",
            actual_status="completed",
            expected_error_code="MODEL_TIMEOUT",
            latency_ms=6.0,
            usage=ModelUsage(),
            cost_usd=0.0,
            **{
                key: value
                for key, value in checks.items()
                if key
                not in {
                    "expected_status",
                    "actual_status",
                    "latency_ms",
                    "usage",
                    "cost_usd",
                }
            },
        ),
    ]

    metrics = summarize_results(results, EvaluationPricing())

    assert metrics.total_tasks == 3
    assert metrics.task_success_rate == round(2 / 3, 6)
    assert metrics.tool_tasks == 1
    assert metrics.tool_selection_accuracy == 1.0
    assert metrics.argument_tasks == 1
    assert metrics.argument_accuracy == 1.0
    assert metrics.exception_tasks == 1
    assert metrics.exception_pass_rate == 0.0
    assert metrics.average_latency_ms == 4.0
    assert metrics.total_cost_usd == 0.004


def test_report_rendering_and_file_output(tmp_path):
    report = asyncio.run(run_evaluation())

    json_payload = json.loads(render_json(report))
    markdown = render_markdown(report)
    json_path = tmp_path / "reports" / "baseline.json"
    markdown_path = tmp_path / "reports" / "baseline.md"
    write_report(
        report,
        json_path=json_path,
        markdown_path=markdown_path,
    )

    assert json_payload["metrics"]["passed_tasks"] == 25
    assert json_payload["results"][0]["id"] == "simple-greeting"
    assert "# Agent Evaluation Report" in markdown
    assert "| Task success | 25/25 (100.0%) |" in markdown
    assert "All fixed tasks met their expected outcomes." in markdown
    assert json.loads(json_path.read_text(encoding="utf-8")) == json_payload
    assert markdown_path.read_text(encoding="utf-8") == markdown


def test_cli_writes_reports_and_returns_success(tmp_path, capfd):
    json_path = tmp_path / "week6.json"
    markdown_path = tmp_path / "week6.md"

    exit_code = main(
        [
            "--json-output",
            str(json_path),
            "--markdown-output",
            str(markdown_path),
            "--prompt-cost-per-million",
            "0",
            "--completion-cost-per-million",
            "0",
        ]
    )

    captured = capfd.readouterr()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert exit_code == 0
    assert payload["metrics"]["passed_tasks"] == 25
    assert payload["metrics"]["total_cost_usd"] == 0
    assert markdown_path.exists()
    assert "25/25" in captured.out
