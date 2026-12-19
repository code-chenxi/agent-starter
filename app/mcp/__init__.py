"""Model Context Protocol server, client, and Agent tool bridge."""

from typing import Any


def __getattr__(name: str) -> Any:
    if name in {"calculate_tool", "create_server"}:
        from app.mcp import server

        value = getattr(server, name)
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["calculate_tool", "create_server"]
