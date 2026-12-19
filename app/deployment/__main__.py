"""Command-line entry point for deployment checks."""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Sequence

from app.deployment.checks import smoke_deployment, validate_deployment_files


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate container files or smoke-test a running deployment."
    )
    parser.add_argument(
        "--files-only",
        action="store_true",
        help="validate Dockerfile, compose.yaml, and .dockerignore",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="repository root used by --files-only",
    )
    parser.add_argument(
        "--base-url",
        help="running deployment URL, for example http://127.0.0.1:8000",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP probe timeout in seconds",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.timeout <= 0:
        print("timeout must be greater than zero", file=sys.stderr)
        return 2
    if args.base_url:
        report = asyncio.run(
            smoke_deployment(
                args.base_url,
                timeout_seconds=args.timeout,
            )
        )
    else:
        report = validate_deployment_files(args.root)
    print(report.model_dump_json(indent=2))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
