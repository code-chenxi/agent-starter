"""Lazy public application entry point.

Keeping application construction lazy lets offline tools such as the evaluation
runner import ``app`` subpackages without initializing storage or model settings.
"""

from __future__ import annotations

from typing import Any


def __getattr__(name: str) -> Any:
    if name == "create_app":
        from app.main import create_app

        globals()[name] = create_app
        return create_app
    if name == "app":
        from app.main import create_app

        application = create_app()
        globals()[name] = application
        return application
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["app", "create_app"]
