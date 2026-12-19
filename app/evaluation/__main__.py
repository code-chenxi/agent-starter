"""Command-line entry point for the fixed offline evaluation suite."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence

from app.evaluation.dataset import DEFAULT_DATASET_PATH, load_evaluation_dataset
from app.evaluation.runner import (
    DEFAULT_COMPLETION_COST_PER_MILLION,
    DEFAULT_PROMPT_COST_PER_MILLION,
    EvaluationPricing,
    render_json,
    render_markdown,
    run_evaluation,
    write_report,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the fixed offline Agent evaluation dataset."
    )
    parser.add_argument(
        "--dataset",
        default=str(DEFAULT_DATASET_PATH),
        help="Path to the evaluation dataset JSON file.",
    )
    parser.add_argument(
        "--json-output",
        help="Write the structured report to this path.",
    )
    parser.add_argument(
        "--markdown-output",
        help="Write the human-readable report to this path.",
    )
    parser.add_argument(
        "--prompt-cost-per-million",
        type=float,
        default=DEFAULT_PROMPT_COST_PER_MILLION,
        help="Prompt token price in USD per one million tokens.",
    )
    parser.add_argument(
        "--completion-cost-per-million",
        type=float,
        default=DEFAULT_COMPLETION_COST_PER_MILLION,
        help="Completion token price in USD per one million tokens.",
    )
    return parser


async def run_from_args(args: argparse.Namespace) -> int:
    dataset = load_evaluation_dataset(args.dataset)
    pricing = EvaluationPricing(
        prompt_per_million=args.prompt_cost_per_million,
        completion_per_million=args.completion_cost_per_million,
    )
    report = await run_evaluation(dataset, pricing=pricing)
    if args.json_output or args.markdown_output:
        write_report(
            report,
            json_path=args.json_output,
            markdown_path=args.markdown_output,
        )
    else:
        print(render_json(report), end="")
    print(render_markdown(report), end="")
    return 0 if report.metrics.failed_tasks == 0 else 1


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return asyncio.run(run_from_args(args))


if __name__ == "__main__":
    raise SystemExit(main())
