"""Run the local MCP smoke command with ``python -m app.mcp``."""

from __future__ import annotations

import argparse
import asyncio
import json

from app.mcp.client import McpClientError
from app.mcp.smoke import run_smoke, safe_error_payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Discover tools and call calculator through a local MCP server."
    )
    parser.add_argument(
        "expr",
        nargs="?",
        default="12*8+5",
        help="arithmetic expression; pass --list to skip the call",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_only",
        help="only discover and list MCP tools",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="connection and request timeout in seconds",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = asyncio.run(
            run_smoke(
                None if args.list_only else args.expr,
                timeout_seconds=args.timeout,
            )
        )
    except McpClientError as exc:
        print(json.dumps(safe_error_payload(exc), ensure_ascii=False))
        return 1
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
