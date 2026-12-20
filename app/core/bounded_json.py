"""Bounded, strict JSON loading for operator-supplied files.

Shared by the evaluation dataset and workbench data loaders.  The
strictness mirrors the provider and stored-JSON rules elsewhere in
the codebase: non-finite
numbers (``NaN``/``Infinity`` literals and overflow such as ``1e999``)
are rejected, integer literals are capped at 1000 digits, and nesting
is capped well below the depth where Python-level consumers would
recurse out.  Every failure is a :class:`BoundedJsonError` so callers
classify it with their own stable error type; ``OSError`` from opening
or reading the file propagates unchanged for the same reason.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

MAX_JSON_INTEGER_DIGITS = 1000
MAX_JSON_DEPTH = 100


class BoundedJsonError(ValueError):
    """A JSON file was oversized, undecodable, or not strict JSON."""


def _reject_json_constant(value: str) -> Any:
    raise BoundedJsonError(f"non-finite JSON number: {value}")


def _parse_json_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise BoundedJsonError(
            "JSON number is outside the finite float range"
        )
    return value


def _parse_json_int(text: str) -> int:
    if len(text.lstrip("-")) > MAX_JSON_INTEGER_DIGITS:
        raise BoundedJsonError("JSON integer literal is too large")
    return int(text)


def _json_depth(value: Any) -> int:
    """Nesting depth of a parsed JSON value, computed iteratively."""
    depth = 0
    stack: list[tuple[Any, int]] = [(value, 1)]
    while stack:
        current, level = stack.pop()
        if isinstance(current, dict):
            depth = max(depth, level)
            stack.extend((item, level + 1) for item in current.values())
        elif isinstance(current, list):
            depth = max(depth, level)
            stack.extend((item, level + 1) for item in current)
    return depth


def read_bounded_json(path: str | Path, *, max_bytes: int) -> Any:
    """Read and strictly parse a JSON file of at most ``max_bytes``.

    Reading stops one byte past the cap, so an oversized file is
    rejected without being materialized whole.  Raises
    :class:`BoundedJsonError` for oversize, invalid UTF-8, malformed
    or non-strict JSON, and excessive nesting; ``OSError`` (missing
    file, directory, permissions) propagates to the caller.
    """
    with Path(path).open("rb") as handle:
        payload = handle.read(max_bytes + 1)
    if len(payload) > max_bytes:
        raise BoundedJsonError(
            f"JSON file exceeds the {max_bytes}-byte limit"
        )
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BoundedJsonError("JSON file is not valid UTF-8") from exc
    try:
        value = json.loads(
            text,
            parse_constant=_reject_json_constant,
            parse_float=_parse_json_float,
            parse_int=_parse_json_int,
        )
    except BoundedJsonError:
        raise
    except (ValueError, RecursionError) as exc:
        raise BoundedJsonError("JSON file is not valid JSON") from exc
    if _json_depth(value) > MAX_JSON_DEPTH:
        raise BoundedJsonError(
            f"JSON nesting exceeds the {MAX_JSON_DEPTH}-level limit"
        )
    return value
