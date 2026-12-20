"""Deterministic offline evaluation runner and report formatting."""

from __future__ import annotations

import asyncio
import json
import logging
import math
from collections.abc import Callable
from pathlib import Path
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agent.runtime import AgentModelCallError
from app.agent.service import AgentService
from app.core.errors import model_error_spec
from app.evaluation.dataset import (
    DEFAULT_DATASET_PATH,
    EvaluationDataset,
    EvaluationTask,
    load_evaluation_dataset,
)
from app.models.base import (
    Message,
    ModelClient,
    ModelClientError,
    ModelResponse,
    ModelResponseError,
    ModelTimeoutError,
    ModelTransientError,
    ModelUsage,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.observability.logging import log_event
from app.tools.registry import build_default_registry

logger = logging.getLogger(__name__)

DEFAULT_PROMPT_COST_PER_MILLION = 0.50
DEFAULT_COMPLETION_COST_PER_MILLION = 1.50

ActualStatus = Literal["completed", "approval_required", "error"]


class EvaluationPricing(BaseModel):
    # ge=0 alone accepts +inf, which would flow into every cost in
    # the report (and render as the non-standard JSON literal
    # Infinity).  Match the settings/tracing cost rule: rates must
    # be finite non-negative numbers.
    model_config = ConfigDict(allow_inf_nan=False)

    prompt_per_million: float = Field(
        default=DEFAULT_PROMPT_COST_PER_MILLION,
        ge=0,
    )
    completion_per_million: float = Field(
        default=DEFAULT_COMPLETION_COST_PER_MILLION,
        ge=0,
    )


class ActualToolCall(BaseModel):
    name: str
    arguments: dict[str, object] = Field(default_factory=dict)
    status: str
    error_code: str | None = None


class TaskEvaluationResult(BaseModel):
    # Latency and cost are report numbers: never let a non-finite
    # value (e.g. cost overflow from huge finite pricing) into a
    # rendered report.
    model_config = ConfigDict(allow_inf_nan=False)

    id: str
    category: str
    scenario: str
    input: str
    passed: bool
    status_match: bool
    error_code_match: bool
    tool_selection_match: bool
    arguments_match: bool
    result_match: bool
    expected_status: ActualStatus
    actual_status: ActualStatus
    expected_error_code: str | None = None
    actual_error_code: str | None = None
    expected_tools: list[str] = Field(default_factory=list)
    actual_tools: list[ActualToolCall] = Field(default_factory=list)
    result: str = ""
    failure_reasons: list[str] = Field(default_factory=list)
    latency_ms: float = Field(ge=0)
    usage: ModelUsage = Field(default_factory=ModelUsage)
    cost_usd: float = Field(ge=0)


class EvaluationMetrics(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    total_tasks: int = Field(ge=0)
    passed_tasks: int = Field(ge=0)
    failed_tasks: int = Field(ge=0)
    task_success_rate: float = Field(ge=0, le=1)
    tool_tasks: int = Field(ge=0)
    tool_selection_passed: int = Field(ge=0)
    tool_selection_accuracy: float = Field(ge=0, le=1)
    argument_tasks: int = Field(ge=0)
    argument_passed: int = Field(ge=0)
    argument_accuracy: float = Field(ge=0, le=1)
    exception_tasks: int = Field(ge=0)
    exception_passed: int = Field(ge=0)
    exception_pass_rate: float = Field(ge=0, le=1)
    average_latency_ms: float = Field(ge=0)
    total_prompt_tokens: int = Field(ge=0)
    total_completion_tokens: int = Field(ge=0)
    total_tokens: int = Field(ge=0)
    total_cost_usd: float = Field(ge=0)
    average_cost_usd: float = Field(ge=0)


class EvaluationReport(BaseModel):
    schema_version: int = 1
    dataset_version: int
    pricing: EvaluationPricing
    metrics: EvaluationMetrics
    results: list[TaskEvaluationResult]


class ScenarioModelClient(ModelClient):
    """Delegate normal tasks while injecting deterministic failures."""

    mode = "mock"

    def __init__(
        self,
        task: EvaluationTask,
        normal_client: ModelClient | None = None,
    ) -> None:
        self.task = task
        self.normal_client = normal_client or MockModelClient()

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        scenario = self.task.scenario
        if scenario == "normal":
            return await self.normal_client.generate(messages, tools)
        if scenario == "unknown_tool":
            if any(message.role == "tool" for message in messages):
                return ModelResponse(
                    content="The unavailable tool was rejected safely.",
                    usage=ModelUsage(prompt_tokens=8, completion_tokens=4),
                )
            expected = self.task.expected.tools[0]
            return ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="call_eval_unknown_1",
                        name=expected.name,
                        arguments=expected.arguments,
                    )
                ],
                usage=ModelUsage(prompt_tokens=8, completion_tokens=4),
            )
        if scenario == "model_timeout":
            raise ModelTimeoutError("simulated evaluation timeout")
        if scenario == "model_transient":
            raise ModelTransientError("simulated evaluation provider outage")
        if scenario == "invalid_model_output":
            raise ModelResponseError("simulated invalid model output")
        raise RuntimeError(f"unsupported evaluation scenario: {scenario}")


def _cost_term(tokens: int, per_million: float) -> float:
    if tokens == 0 or per_million == 0:
        return 0.0
    # Scale to millions before multiplying: tokens * per_million
    # can overflow to inf even when the true cost is finite
    # (10 tokens at 1e308 per million costs a finite 1e303).
    # Same rule as tracing calculate_estimated_cost (#273).
    return (tokens / 1_000_000) * per_million


def _require_finite_cost(cost: float) -> float:
    if not math.isfinite(cost):
        # Finite but absurd pricing can still overflow the float
        # range; fail loudly instead of reporting an inf cost.
        raise ValueError(
            "evaluation cost is outside the finite float range; "
            "check the per-million pricing"
        )
    return round(cost, 12)


def calculate_cost(
    usage: ModelUsage,
    pricing: EvaluationPricing,
) -> float:
    try:
        cost = _cost_term(
            usage.prompt_tokens, pricing.prompt_per_million
        ) + _cost_term(
            usage.completion_tokens, pricing.completion_per_million
        )
    except OverflowError:
        # A huge stored token count overflows int-to-float
        # conversion; classify it like any other out-of-range
        # cost instead of leaking a bare OverflowError.
        cost = math.inf
    return _require_finite_cost(cost)


def _result_matches(task: EvaluationTask, status: ActualStatus, result: str) -> bool:
    if status != "completed":
        return True
    expected = task.expected
    if expected.result_equals is not None and result != expected.result_equals:
        return False
    if (
        expected.result_contains is not None
        and expected.result_contains not in result
    ):
        return False
    return True


def _evaluate_task_result(
    task: EvaluationTask,
    *,
    actual_status: ActualStatus,
    actual_error_code: str | None,
    result: str,
    steps: list,
    latency_ms: float,
    usage: ModelUsage,
    pricing: EvaluationPricing,
) -> TaskEvaluationResult:
    expected = task.expected
    expected_tool_names = [tool.name for tool in expected.tools]
    actual_tools = [
        ActualToolCall(
            name=step.tool,
            arguments=step.arguments,
            status=step.status,
            error_code=step.error_code,
        )
        for step in steps
    ]
    actual_tool_names = [tool.name for tool in actual_tools]
    tool_selection_match = actual_tool_names == expected_tool_names
    arguments_match = tool_selection_match and all(
        actual.arguments == expected_tool.arguments
        for actual, expected_tool in zip(actual_tools, expected.tools, strict=True)
    )
    status_match = actual_status == expected.status
    error_code_match = (
        expected.status != "error"
        or actual_error_code == expected.error_code
    )
    result_match = _result_matches(task, actual_status, result)

    failure_reasons: list[str] = []
    if not status_match:
        failure_reasons.append(
            f"status expected {expected.status}, got {actual_status}"
        )
    if not error_code_match:
        failure_reasons.append(
            f"error_code expected {expected.error_code}, got {actual_error_code}"
        )
    if not tool_selection_match:
        failure_reasons.append(
            f"tools expected {expected_tool_names}, got {actual_tool_names}"
        )
    elif not arguments_match:
        failure_reasons.append("tool arguments did not match the expected values")
    if not result_match:
        failure_reasons.append("final result did not match the expected text")

    return TaskEvaluationResult(
        id=task.id,
        category=task.category,
        scenario=task.scenario,
        input=task.input,
        passed=not failure_reasons,
        status_match=status_match,
        error_code_match=error_code_match,
        tool_selection_match=tool_selection_match,
        arguments_match=arguments_match,
        result_match=result_match,
        expected_status=expected.status,
        actual_status=actual_status,
        expected_error_code=expected.error_code,
        actual_error_code=actual_error_code,
        expected_tools=expected_tool_names,
        actual_tools=actual_tools,
        result=result,
        failure_reasons=failure_reasons,
        latency_ms=latency_ms,
        usage=usage,
        cost_usd=calculate_cost(usage, pricing),
    )


async def _run_task(
    task: EvaluationTask,
    *,
    pricing: EvaluationPricing,
    normal_client_factory: Callable[[], ModelClient],
) -> TaskEvaluationResult:
    registry = build_default_registry()
    client = ScenarioModelClient(task, normal_client_factory())
    service = AgentService(client, registry)
    started = perf_counter()
    actual_status: ActualStatus
    actual_error_code: str | None = None
    result = ""
    steps = []
    usage = ModelUsage()
    try:
        # run_for_execution retains the partial result (executed
        # steps, accumulated usage) when a model call fails mid-run;
        # service.run() would unwrap it to the bare model error and
        # the report would claim no tool ran and no tokens were used.
        run_result = await service.run_for_execution(task.input)
        steps = run_result.steps
        usage = run_result.usage
        result = run_result.content or ""
        if run_result.stopped_reason == "approval_required":
            actual_status = "approval_required"
        else:
            error = AgentService.error_for(run_result)
            if error is None and run_result.stopped_reason == "completed":
                actual_status = "completed"
            elif error is None:
                actual_status = "error"
                actual_error_code = "AGENT_MAX_STEPS_EXCEEDED"
            else:
                actual_status = "error"
                actual_error_code = error.code
    except AgentModelCallError as exc:
        steps = exc.result.steps
        usage = exc.result.usage
        result = exc.result.content or ""
        actual_status = "error"
        actual_error_code = model_error_spec(exc.error).code
    except ModelClientError as exc:
        actual_status = "error"
        actual_error_code = model_error_spec(exc).code
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        # One task's unexpected failure must not abort the whole
        # evaluation and lose every other result.  Classify it as
        # that task's internal error; the exception message stays
        # out of the report (it may carry provider or input detail).
        log_event(
            logger,
            logging.ERROR,
            "evaluation.task.failed",
            task_id=task.id,
            exception_type=type(exc).__name__,
        )
        actual_status = "error"
        actual_error_code = "INTERNAL_ERROR"
    latency_ms = round((perf_counter() - started) * 1000, 3)
    return _evaluate_task_result(
        task,
        actual_status=actual_status,
        actual_error_code=actual_error_code,
        result=result,
        steps=steps,
        latency_ms=latency_ms,
        usage=usage,
        pricing=pricing,
    )


def _ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 6)


def summarize_results(
    results: list[TaskEvaluationResult],
    pricing: EvaluationPricing,
) -> EvaluationMetrics:
    total_tasks = len(results)
    passed_tasks = sum(result.passed for result in results)

    tool_results = [
        result for result in results if result.expected_tools or result.actual_tools
    ]
    tool_selection_passed = sum(
        result.tool_selection_match for result in tool_results
    )
    argument_results = [result for result in results if result.expected_tools]
    argument_passed = sum(result.arguments_match for result in argument_results)
    exception_results = [
        result
        for result in results
        if result.category in {"failure", "anomalous"}
        or result.scenario != "normal"
    ]
    exception_passed = sum(
        result.passed and result.actual_status == "error"
        for result in exception_results
    )
    total_prompt_tokens = sum(result.usage.prompt_tokens for result in results)
    total_completion_tokens = sum(
        result.usage.completion_tokens for result in results
    )
    total_tokens = sum(result.usage.total_tokens for result in results)
    # Per-task costs are finite and non-negative, so a non-finite
    # sum is a true overflow of the total; classify it like a
    # per-task cost overflow instead of letting EvaluationMetrics
    # surface a raw ValidationError for the inf total/average.
    total_cost = _require_finite_cost(
        sum(result.cost_usd for result in results)
    )

    return EvaluationMetrics(
        total_tasks=total_tasks,
        passed_tasks=passed_tasks,
        failed_tasks=total_tasks - passed_tasks,
        task_success_rate=_ratio(passed_tasks, total_tasks),
        tool_tasks=len(tool_results),
        tool_selection_passed=tool_selection_passed,
        tool_selection_accuracy=_ratio(
            tool_selection_passed,
            len(tool_results),
        ),
        argument_tasks=len(argument_results),
        argument_passed=argument_passed,
        argument_accuracy=_ratio(argument_passed, len(argument_results)),
        exception_tasks=len(exception_results),
        exception_passed=exception_passed,
        exception_pass_rate=_ratio(exception_passed, len(exception_results)),
        average_latency_ms=round(
            sum(result.latency_ms for result in results) / total_tasks,
            3,
        )
        if total_tasks
        else 0.0,
        total_prompt_tokens=total_prompt_tokens,
        total_completion_tokens=total_completion_tokens,
        total_tokens=total_tokens,
        total_cost_usd=total_cost,
        average_cost_usd=round(total_cost / total_tasks, 12)
        if total_tasks
        else 0.0,
    )


async def run_evaluation(
    dataset: EvaluationDataset | None = None,
    *,
    pricing: EvaluationPricing | None = None,
    normal_client_factory: Callable[[], ModelClient] = MockModelClient,
) -> EvaluationReport:
    active_dataset = dataset or load_evaluation_dataset(DEFAULT_DATASET_PATH)
    active_pricing = pricing or EvaluationPricing()
    results = [
        await _run_task(
            task,
            pricing=active_pricing,
            normal_client_factory=normal_client_factory,
        )
        for task in active_dataset.tasks
    ]
    return EvaluationReport(
        dataset_version=active_dataset.version,
        pricing=active_pricing,
        metrics=summarize_results(results, active_pricing),
        results=results,
    )


def render_json(report: EvaluationReport) -> str:
    return json.dumps(
        report.model_dump(mode="json"),
        ensure_ascii=False,
        indent=2,
    ) + "\n"


def render_markdown(report: EvaluationReport) -> str:
    metrics = report.metrics
    lines = [
        "# Agent Evaluation Report",
        "",
        f"- Dataset version: {report.dataset_version}",
        (
            "- Pricing per million tokens: "
            f"${report.pricing.prompt_per_million:.2f} prompt / "
            f"${report.pricing.completion_per_million:.2f} completion"
        ),
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        (
            f"| Task success | {metrics.passed_tasks}/{metrics.total_tasks} "
            f"({metrics.task_success_rate:.1%}) |"
        ),
        (
            f"| Tool selection accuracy | {metrics.tool_selection_passed}/"
            f"{metrics.tool_tasks} ({metrics.tool_selection_accuracy:.1%}) |"
        ),
        (
            f"| Argument accuracy | {metrics.argument_passed}/"
            f"{metrics.argument_tasks} ({metrics.argument_accuracy:.1%}) |"
        ),
        (
            f"| Exception handling pass | {metrics.exception_passed}/"
            f"{metrics.exception_tasks} ({metrics.exception_pass_rate:.1%}) |"
        ),
        f"| Average latency | {metrics.average_latency_ms:.3f} ms |",
        f"| Total tokens | {metrics.total_tokens:,} |",
        f"| Total cost | ${metrics.total_cost_usd:.8f} |",
        f"| Average cost | ${metrics.average_cost_usd:.8f} |",
        "",
        "## Tasks",
        "",
        "| Task | Category | Result | Status | Tools | Latency | Cost |",
        "| --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for result in report.results:
        outcome = "PASS" if result.passed else "FAIL"
        tools = ", ".join(tool.name for tool in result.actual_tools) or "none"
        lines.append(
            f"| `{result.id}` | {result.category} | {outcome} | "
            f"{result.actual_status} | {tools} | "
            f"{result.latency_ms:.3f} ms | ${result.cost_usd:.8f} |"
        )
    failures = [result for result in report.results if not result.passed]
    if failures:
        lines.extend(["", "## Failures", ""])
        for result in failures:
            reasons = "; ".join(result.failure_reasons)
            lines.append(f"- `{result.id}`: {reasons}")
    else:
        lines.extend(["", "All fixed tasks met their expected outcomes."])
    return "\n".join(lines) + "\n"


def write_report(
    report: EvaluationReport,
    *,
    json_path: str | Path | None = None,
    markdown_path: str | Path | None = None,
) -> None:
    if json_path is not None:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_json(report), encoding="utf-8")
    if markdown_path is not None:
        path = Path(markdown_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_markdown(report), encoding="utf-8")
