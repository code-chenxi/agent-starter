"""Command-line entry point for the fixed RAG retrieval evaluation."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from app.rag.evaluation.dataset import (
    DEFAULT_CORPUS_PATH,
    DEFAULT_QUESTIONS_PATH,
    load_rag_evaluation_dataset,
)
from app.rag.evaluation.runner import (
    render_rag_json,
    render_rag_markdown,
    run_rag_evaluation,
    write_rag_report,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the fixed RAG retrieval evaluation."
    )
    parser.add_argument(
        "--questions",
        default=str(DEFAULT_QUESTIONS_PATH),
        help="Path to the RAG evaluation dataset JSON file.",
    )
    parser.add_argument(
        "--corpus",
        default=str(DEFAULT_CORPUS_PATH),
        help="Path to the Markdown corpus directory.",
    )
    parser.add_argument("--json-output")
    parser.add_argument("--markdown-output")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    dataset = load_rag_evaluation_dataset(args.questions)
    report = run_rag_evaluation(dataset, corpus_path=args.corpus)
    if args.json_output or args.markdown_output:
        write_rag_report(
            report,
            json_path=args.json_output,
            markdown_path=args.markdown_output,
        )
    else:
        print(render_rag_json(report), end="")
    print(render_rag_markdown(report), end="")
    return 0 if report.status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
