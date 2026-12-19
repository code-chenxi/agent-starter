"""Server-Sent Events formatting."""

from __future__ import annotations

import json

from app.agent.models import AgentEvent


def format_sse(event: AgentEvent) -> str:
    payload = json.dumps(
        event.data,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return f"event: {event.type}\ndata: {payload}\n\n"


def parse_sse(text: str) -> list[tuple[str, dict]]:
    parsed: list[tuple[str, dict]] = []
    for frame in text.strip().split("\n\n"):
        if not frame.strip():
            continue
        lines = frame.splitlines()
        event_name = next(
            line.removeprefix("event: ")
            for line in lines
            if line.startswith("event: ")
        )
        data = next(
            line.removeprefix("data: ")
            for line in lines
            if line.startswith("data: ")
        )
        parsed.append((event_name, json.loads(data)))
    return parsed
