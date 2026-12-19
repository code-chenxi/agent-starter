"""Offline parity and latency checks for manual and LangGraph orchestration."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import statistics
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter
from typing import Literal, Protocol

from app.agent.loop import AgentLoop
from app.agent.models import AgentRunResult
from app.agent.service import AgentService
from app.frameworks.langgraph_adapter import LangGraphAgent
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ToolCall,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.tools.registry import ToolRegistry, build_default_registry

RunnerKind = Literal["manual", "langgraph"]


class AsyncRunner(Protocol):
    async def run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult: ...


class _SequenceModel(ModelClient):
    mode = "mock"

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = list(responses)

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        del messages, tools
        return self._responses.pop(0)


@dataclass(frozen=True, slots=True)
class _Observation:
    content: str | None
    stopped_reason: str
    public_error: str | None
    model_calls: int
    tools: list[str]
    arguments: list[dict]
    step_statuses: list[str]
    step_error_codes: list[str | None]


@dataclass(frozen=True, slots=True)
class _Scenario:
    name: str
    factory: Callable[[RunnerKind], tuple[AsyncRunner, str]]
    description: str


@dataclass(frozen=True, slots=True)
class _ParityResult:
    name: str
    description: str
    matched: bool
    manual: dict
    langgraph: dict


def _runner(
    kind: RunnerKind,
    model_client: ModelClient,
    registry: ToolRegistry,
    *,
    max_steps: int = 6,
    allowed_tools: set[str] | None = None,
) -> AsyncRunner:
    if kind == "manual":
        return AgentLoop(
            model_client,
            registry,
            max_steps=max_steps,
            allowed_tools=allowed_tools,
        )
    return LangGraphAgent(
        model_client,
        registry,
        max_steps=max_steps,
        allowed_tools=allowed_tools,
    )


def _multi_step_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    return (
        _runner(
            kind,
            MockModelClient(),
            build_default_registry(),
            max_steps=4,
        ),
        "multi 23*4 -> parity review",
    )


def _disallowed_tool_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    model = _SequenceModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="blocked-1",
                        name="make_todo",
                        arguments={"text": "must not run"},
                    )
                ]
            ),
            ModelResponse(content="Recovered without the blocked tool."),
        ]
    )
    return (
        _runner(
            kind,
            model,
            build_default_registry(),
            allowed_tools={"calculator"},
        ),
        "try a blocked tool",
    )


def _unknown_tool_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    model = _SequenceModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="missing-1",
                        name="missing_tool",
                        arguments={},
                    )
                ]
            ),
            ModelResponse(content="Recovered after the unknown tool."),
        ]
    )
    return _runner(kind, model, build_default_registry()), "use a missing tool"


def _tool_failure_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    model = _SequenceModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="failed-1",
                        name="calculator",
                        arguments={"expr": "1/0"},
                    )
                ]
            ),
            ModelResponse(content="Recovered after the failed tool."),
        ]
    )
    return _runner(kind, model, build_default_registry()), "calculate 1/0"


def _approval_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    return (
        _runner(
            kind,
            MockModelClient(),
            build_default_registry(),
            max_steps=3,
        ),
        "delete record-parity",
    )


def _step_limit_factory(kind: RunnerKind) -> tuple[AsyncRunner, str]:
    responses = [
        ModelResponse(
            tool_calls=[
                ToolCall(
                    id=f"step-{number}",
                    name="calculator",
                    arguments={"expr": f"{number}+1"},
                )
            ]
        )
        for number in range(1, 4)
    ]
    return (
        _runner(
            kind,
            _SequenceModel(responses),
            build_default_registry(),
            max_steps=2,
        ),
        "run until the step limit",
    )


SCENARIOS = (
    _Scenario(
        "multi_step",
        _multi_step_factory,
        "Two correlated tool calls and a final response.",
    ),
    _Scenario(
        "disallowed_tool",
        _disallowed_tool_factory,
        "A tool outside the allow-list is rejected.",
    ),
    _Scenario(
        "unknown_tool",
        _unknown_tool_factory,
        "An unregistered tool is recorded as an error.",
    ),
    _Scenario(
        "tool_failure",
        _tool_failure_factory,
        "A failing tool is contained and the model recovers.",
    ),
    _Scenario(
        "approval_pause",
        _approval_factory,
        "A high-risk tool pauses before execution.",
    ),
    _Scenario(
        "step_limit",
        _step_limit_factory,
        "Repeated tool calls stop at max_steps.",
    ),
)


def _observe(result: AgentRunResult) -> _Observation:
    error = AgentService.error_for(result)
    return _Observation(
        content=result.content,
        stopped_reason=result.stopped_reason,
        public_error=error.code if error else None,
        model_calls=result.model_calls,
        tools=[step.tool for step in result.steps],
        arguments=[step.arguments for step in result.steps],
        step_statuses=[step.status for step in result.steps],
        step_error_codes=[step.error_code for step in result.steps],
    )


async def _run_observation(
    scenario: _Scenario,
    kind: RunnerKind,
) -> _Observation:
    runner, text = scenario.factory(kind)
    result = await runner.run(text, request_id=f"parity-{scenario.name}")
    return _observe(result)


def _count_code(path: Path) -> dict[str, int]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return {
        "lines": len(lines),
        "nonblank_lines": sum(1 for line in lines if line.strip()),
    }


def _code_surface(root: Path) -> dict:
    manual_files = ["app/agent/loop.py", "app/agent/runtime.py"]
    langgraph_files = [
        "app/frameworks/langgraph_adapter.py",
        "app/agent/runtime.py",
    ]
    all_paths = sorted(set(manual_files + langgraph_files))
    files = {
        relative: _count_code(root / relative)
        for relative in all_paths
    }

    def summarize(paths: list[str]) -> dict:
        return {
            "files": paths,
            "lines": sum(files[path]["lines"] for path in paths),
            "nonblank_lines": sum(
                files[path]["nonblank_lines"] for path in paths
            ),
        }

    return {
        "files": files,
        "manual": summarize(manual_files),
        "langgraph": summarize(langgraph_files),
        "note": (
            "Physical line counts include comments and formatting. "
            "Both paths share app/agent/runtime.py."
        ),
    }


@contextlib.contextmanager
def _quiet_expected_failures():
    names = (
        "app.agent.runtime",
        "app.agent.loop",
        "app.frameworks.langgraph_adapter",
    )
    loggers = [logging.getLogger(name) for name in names]
    previous = [item.level for item in loggers]
    try:
        for item in loggers:
            item.setLevel(logging.CRITICAL + 1)
        yield
    finally:
        for item, level in zip(loggers, previous, strict=True):
            item.setLevel(level)


async def _measure_latency(iterations: int) -> dict:
    results: dict[str, dict[str, dict[str, float]]] = {
        "manual": {},
        "langgraph": {},
    }
    for kind in ("manual", "langgraph"):
        for scenario in SCENARIOS:
            durations: list[float] = []
            for _ in range(iterations):
                runner, text = scenario.factory(kind)
                started = perf_counter()
                await runner.run(text)
                durations.append((perf_counter() - started) * 1000)
            results[kind][scenario.name] = {
                "mean_ms": round(statistics.mean(durations), 3),
                "median_ms": round(statistics.median(durations), 3),
                "max_ms": round(max(durations), 3),
            }
    return results


def run_benchmark(
    *,
    iterations: int = 10,
    root: Path | None = None,
) -> dict:
    if not 1 <= iterations <= 1000:
        raise ValueError("iterations must be between 1 and 1000")
    workspace = root or Path(__file__).resolve().parents[2]

    async def compare_all() -> list[_ParityResult]:
        results: list[_ParityResult] = []
        for scenario in SCENARIOS:
            manual = await _run_observation(scenario, "manual")
            langgraph = await _run_observation(scenario, "langgraph")
            results.append(
                _ParityResult(
                    name=scenario.name,
                    description=scenario.description,
                    matched=manual == langgraph,
                    manual=asdict(manual),
                    langgraph=asdict(langgraph),
                )
            )
        return results

    with _quiet_expected_failures():
        parity_results = asyncio.run(compare_all())
        latency = asyncio.run(_measure_latency(iterations))
    matched_count = sum(result.matched for result in parity_results)
    return {
        "parity_passed": matched_count == len(parity_results),
        "parity_matched": matched_count,
        "parity_total": len(parity_results),
        "scenarios": [asdict(result) for result in parity_results],
        "code_surface": _code_surface(workspace),
        "latency_iterations": iterations,
        "latency": latency,
        "latency_note": (
            "Timings include runner construction, are offline, and vary by host."
        ),
    }


def render_markdown(report: dict) -> str:
    lines = [
        "# Week 9 Framework Comparison",
        "",
        "Deterministic offline comparison of the framework-free Agent Loop "
        "and the LangGraph adapter. Durations and diagnostic text are "
        "excluded from parity checks.",
        "",
        "## Result",
        "",
        f"- Parity: **{report['parity_matched']}/"
        f"{report['parity_total']} scenarios matched**",
        f"- Benchmark iterations per scenario: **{report['latency_iterations']}**",
        f"- Network required: **no**",
        "",
        "## Parity Scenarios",
        "",
        "| Scenario | Observation | Result |",
        "| --- | --- | --- |",
    ]
    for scenario in report["scenarios"]:
        lines.append(
            f"| `{scenario['name']}` | {scenario['description']} | "
            f"{'match' if scenario['matched'] else 'mismatch'} |"
        )

    surface = report["code_surface"]
    lines.extend(
        [
            "",
            "## Code Surface",
            "",
            "| File | Physical lines | Nonblank lines |",
            "| --- | ---: | ---: |",
        ]
    )
    for path, counts in surface["files"].items():
        lines.append(
            f"| `{path}` | {counts['lines']} | "
            f"{counts['nonblank_lines']} |"
        )
    lines.extend(
        [
            "",
            f"- Manual runner plus shared runtime: "
            f"**{surface['manual']['lines']} physical lines** "
            f"({surface['manual']['nonblank_lines']} nonblank).",
            f"- LangGraph adapter plus shared runtime: "
            f"**{surface['langgraph']['lines']} physical lines** "
            f"({surface['langgraph']['nonblank_lines']} nonblank).",
            f"- {surface['note']}",
            "",
            "## Offline Latency",
            "",
            "| Scenario | Manual mean | LangGraph mean |",
            "| --- | ---: | ---: |",
        ]
    )
    for name, manual in report["latency"]["manual"].items():
        graph = report["latency"]["langgraph"][name]
        lines.append(
            f"| `{name}` | {manual['mean_ms']:.3f} ms | "
            f"{graph['mean_ms']:.3f} ms |"
        )
    lines.extend(
        [
            "",
            report["latency_note"],
            "",
            "## Interpretation",
            "",
            "The manual loop remains the default and teaching baseline. "
            "LangGraph adds explicit state and routing nodes without taking "
            "ownership of tool authorization, validation, persistence, "
            "approvals, or public error mapping.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare manual and LangGraph Agent orchestration offline."
    )
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--markdown-output", type=Path)
    args = parser.parse_args(argv)

    report = run_benchmark(iterations=args.iterations)
    markdown = render_markdown(report)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    if args.markdown_output:
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.write_text(markdown, encoding="utf-8")

    if not args.json_output and not args.markdown_output:
        print(markdown, end="")
    else:
        print(
            json.dumps(
                {
                    "parity_passed": report["parity_passed"],
                    "parity_matched": report["parity_matched"],
                    "parity_total": report["parity_total"],
                    "latency_iterations": report["latency_iterations"],
                },
                separators=(",", ":"),
            )
        )
    return 0 if report["parity_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
