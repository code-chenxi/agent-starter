"""Build or check the generated static workbench page."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from app.workbench.docs_render import build_docs_site
from app.workbench.build import (
    WorkbenchDataError,
    build_board_html,
    build_workbench_html,
    load_workbench_data,
)

DEFAULT_DATA = Path("docs/workbench/progress.json")
DEFAULT_OUTPUT = Path("docs/workbench/index.html")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate the static 12-week workbench from progress.json."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the generated output is missing or stale",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        rendered = build_workbench_html(load_workbench_data(args.data))
    except WorkbenchDataError as exc:
        print(exc)
        return 1
    if args.check:
        try:
            current = args.output.read_text(encoding="utf-8")
        except OSError:
            print(f"workbench output is missing: {args.output}")
            return 1
        if current != rendered:
            print(f"workbench output is stale: {args.output}")
            return 1
        print(f"workbench output is current: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"generated {args.output}")
    board = args.output.parent / "board" / "index.html"
    board.parent.mkdir(parents=True, exist_ok=True)
    board.write_text(
        build_board_html(load_workbench_data(args.data)),
        encoding="utf-8",
    )
    print(f"generated {board}")
    pages = build_docs_site()
    print(f"generated {pages} in-site doc pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
