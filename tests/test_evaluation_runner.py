import asyncio
import json
import math

import pytest
from pydantic import ValidationError

from app.evaluation.__main__ import main
from app.evaluation.dataset import EvaluationDataset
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
from app.models.base import (
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ModelUsage,
    ToolCall,
)
from app.models.mock import MockModelClient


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


def _dataset(tasks):
    return EvaluationDataset.model_validate({"version": 1, "tasks": tasks})


def test_model_failure_after_tool_keeps_steps_and_usage():
    class ToolThenTimeout(ModelClient):
        mode = "mock"

        async def generate(self, messages, tools=None):
            if any(message.role == "tool" for message in messages):
                raise ModelTimeoutError("follow-up timed out")
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="call-1",
                        name="calculator",
                        arguments={"expr": "6*7"},
                    )
                ],
                usage=ModelUsage(prompt_tokens=10, completion_tokens=5),
            )

    task = {
        "category": "failure",
        "scenario": "normal",
        "input": "calc 6*7",
        "expected": {
            "status": "error",
            "error_code": "MODEL_TIMEOUT",
            "tools": [{"name": "calculator", "arguments": {"expr": "6*7"}}],
        },
    }
    dataset = _dataset(
        [{**task, "id": f"tool-timeout-{index:02d}"} for index in range(20)]
    )

    report = asyncio.run(
        run_evaluation(dataset, normal_client_factory=ToolThenTimeout)
    )

    assert report.metrics.passed_tasks == 20
    assert report.metrics.tool_selection_accuracy == 1.0
    assert report.metrics.argument_accuracy == 1.0
    assert report.metrics.total_prompt_tokens == 200
    assert report.metrics.total_completion_tokens == 100
    assert report.metrics.total_tokens == 300
    first = report.results[0]
    assert [tool.name for tool in first.actual_tools] == ["calculator"]
    assert first.actual_tools[0].arguments == {"expr": "6*7"}
    assert first.actual_tools[0].status == "completed"
    assert first.usage.total_tokens == 15


def test_unexpected_task_exception_is_isolated_per_task():
    class ExplodingClient(ModelClient):
        mode = "mock"

        def __init__(self):
            self.delegate = MockModelClient()

        async def generate(self, messages, tools=None):
            if any(
                message.content and "explode-marker" in message.content
                for message in messages
            ):
                raise RuntimeError("private-explosion-detail")
            return await self.delegate.generate(messages, tools)

    greeting = {
        "category": "simple",
        "scenario": "normal",
        "input": "hello",
        "expected": {
            "status": "completed",
            "result_contains": "calc",
            "tools": [],
        },
    }
    tasks = [
        {**greeting, "id": f"greeting-{index:02d}"} for index in range(19)
    ]
    tasks.append(
        {
            **greeting,
            "id": "exploding-task",
            "input": "explode-marker",
        }
    )

    report = asyncio.run(
        run_evaluation(_dataset(tasks), normal_client_factory=ExplodingClient)
    )

    assert report.metrics.total_tasks == 20
    assert report.metrics.passed_tasks == 19
    assert report.metrics.failed_tasks == 1
    exploded = report.results[-1]
    assert exploded.passed is False
    assert exploded.actual_status == "error"
    assert exploded.actual_error_code == "INTERNAL_ERROR"
    assert "private-explosion-detail" not in render_json(report)
    assert "private-explosion-detail" not in render_markdown(report)


@pytest.mark.parametrize("field", ["prompt_per_million", "completion_per_million"])
@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan])
def test_pricing_rejects_non_finite_rates(field, value):
    with pytest.raises(ValidationError):
        EvaluationPricing(**{field: value})


def test_calculate_cost_rejects_overflow_from_finite_pricing():
    pricing = EvaluationPricing(prompt_per_million=1e308)
    # 1e9 tokens at 1e308 per million is a true 1e311 overflow;
    # 1e6 tokens would cost a finite 1e308 once scaled first.
    usage = ModelUsage(prompt_tokens=1_000_000_000)

    with pytest.raises(ValueError, match="finite float range"):
        calculate_cost(usage, pricing)


def test_calculate_cost_finite_huge_cost_survives_intermediate_scaling():
    # 10 tokens at 1e308 per million costs a finite 1e303; the
    # unscaled product 10 * 1e308 overflowed to inf first.
    pricing = EvaluationPricing(
        prompt_per_million=1e308,
        completion_per_million=0,
    )

    assert calculate_cost(
        ModelUsage(prompt_tokens=10), pricing
    ) == pytest.approx(1e303)


def test_calculate_cost_huge_token_count_is_classified_not_overflow_error():
    with pytest.raises(ValueError, match="finite float range"):
        calculate_cost(
            ModelUsage(prompt_tokens=10**400),
            EvaluationPricing(prompt_per_million=1.0),
        )
    # A zero rate makes the true cost exactly zero, however
    # large the stored token count is.
    assert (
        calculate_cost(
            ModelUsage(
                prompt_tokens=10**400,
                completion_tokens=10**400,
            ),
            EvaluationPricing(
                prompt_per_million=0,
                completion_per_million=0,
            ),
        )
        == 0.0
    )
    # Zero tokens likewise cost zero at any finite rate.
    assert (
        calculate_cost(
            ModelUsage(),
            EvaluationPricing(prompt_per_million=1e308),
        )
        == 0.0
    )


def test_summarize_results_total_cost_overflow_is_classified():
    def result(task_id, cost_usd):
        return TaskEvaluationResult(
            id=task_id,
            category="simple",
            scenario="normal",
            input="hello",
            passed=True,
            status_match=True,
            error_code_match=True,
            tool_selection_match=True,
            arguments_match=True,
            result_match=True,
            expected_status="completed",
            actual_status="completed",
            latency_ms=1.0,
            cost_usd=cost_usd,
        )

    # Each per-task cost is finite, but their total overflows;
    # that must surface as the classified ValueError, not a raw
    # pydantic ValidationError from EvaluationMetrics.
    with pytest.raises(ValueError, match="finite float range"):
        summarize_results(
            [result("a", 1e308), result("b", 1e308)],
            EvaluationPricing(),
        )


@pytest.mark.parametrize(
    "argv",
    [
        ["--prompt-cost-per-million", "inf"],
        ["--prompt-cost-per-million", "1e999"],
        ["--completion-cost-per-million", "nan"],
        ["--completion-cost-per-million=-1"],
        ["--prompt-cost-per-million", "not-a-number"],
    ],
)
def test_cli_rejects_non_finite_or_negative_rates(argv, capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(argv)

    assert excinfo.value.code == 2
    error = capsys.readouterr().err
    assert "finite non-negative" in error or "invalid float" in error
