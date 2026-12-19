"""Small JSON logging adapter used by asynchronous request paths."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.observability.context import get_request_id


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
    payload.update(fields)
    logger.log(
        level,
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
    )
