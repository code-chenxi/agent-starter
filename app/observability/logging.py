"""Small JSON logging adapter used by asynchronous request paths.

Every event carries the correlation ids bound in
:mod:`app.observability.context` (``request_id`` for the inbound
request or programmatic run, ``task_id`` for the persisted agent
task) unless the caller passes one explicitly; an explicit empty
value falls back to the bound context, and an id bound nowhere is
omitted rather than logged as ``null``.

Field values are sanitized before serialization as
defense-in-depth: a field whose name marks it as carrying
parameter or credential content (``arguments``, ``token``,
``api_key``, ``authorization``, ``password``, ``secret``,
input/output text, ``decided_by``, ...) is replaced with
``"[redacted]"`` at any nesting depth, and a value JSON cannot
represent becomes a ``"<TypeName>"`` placeholder instead of
crashing the logging call or leaking through ``repr``.  Callers
must still pass counts/codes/ids rather than content; the
redaction only keeps a mistaken field from becoming a leak.
"""

from __future__ import annotations

import json
import logging
import math
from typing import Any

from app.observability.context import get_request_id, get_task_id

REDACTED = "[redacted]"

# Exact field names whose values are content, never log material.
_SENSITIVE_KEYS = frozenset(
    {
        "argument",
        "arguments",
        "args",
        "api_key",
        "apikey",
        "authorization",
        "content",
        "credential",
        "credentials",
        "decided_by",
        "error_message",
        "input",
        "input_text",
        "message",
        "output",
        "output_text",
        "password",
        "passwd",
        "prompt",
        "result",
        "secret",
        "text",
        "token",
    }
)
# Substrings that mark a field as credential-bearing wherever they
# appear in the name (``access_token``, ``client_secret``, ...).
# Count-shaped names (``prompt_tokens``, ``token_count``) are usage
# numbers, not credentials, and stay loggable.
_SENSITIVE_SUBSTRINGS = (
    "api_key",
    "apikey",
    "authorization",
    "credential",
    "password",
    "secret",
)


def _is_sensitive_key(key: str) -> bool:
    normalized = key.strip().lower()
    if normalized in _SENSITIVE_KEYS:
        return True
    if normalized.endswith(("_count", "_tokens")):
        return False
    if normalized.endswith("_token") or normalized.startswith("token_"):
        return True
    return any(part in normalized for part in _SENSITIVE_SUBSTRINGS)


def _sanitize(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        # JSON has no Infinity/NaN; emit null rather than the
        # invalid literals json.dumps would otherwise produce.
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {
            str(key): (
                REDACTED if _is_sensitive_key(str(key)) else _sanitize(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_sanitize(item) for item in value]
    return f"<{type(value).__name__}>"


def log_event(
    logger: logging.Logger,
    level: int,
    event: str,
    **fields: Any,
) -> None:
    payload: dict[str, Any] = {"event": event}
    request_id = fields.pop("request_id", None) or get_request_id()
    if request_id:
        payload["request_id"] = request_id
    task_id = fields.pop("task_id", None) or get_task_id()
    if task_id:
        payload["task_id"] = task_id
    for key, value in fields.items():
        payload[key] = REDACTED if _is_sensitive_key(key) else _sanitize(value)
    logger.log(
        level,
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
