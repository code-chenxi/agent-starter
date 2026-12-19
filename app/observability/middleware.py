"""Pure ASGI middleware that correlates and logs every HTTP request."""

from __future__ import annotations

import asyncio
import json
import logging
from time import perf_counter

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.observability.context import (
    REQUEST_ID_HEADER,
    normalize_request_id,
    reset_request_id,
    set_request_id,
)
from app.observability.logging import log_event

logger = logging.getLogger(__name__)


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = normalize_request_id(
            Headers(scope=scope).get(REQUEST_ID_HEADER)
        )
        token = set_request_id(request_id)
        method = scope.get("method", "")
        path = scope.get("path", "")
        started = perf_counter()
        status_code = 500
        cancelled = False
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal response_started, status_code
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != b"x-request-id"
                ]
                headers.append(
                    (REQUEST_ID_HEADER.lower().encode("ascii"), request_id.encode("ascii"))
                )
                message = {**message, "headers": headers}
            await send(message)

        log_event(
            logger,
            logging.INFO,
            "http.request.started",
            method=method,
            path=path,
            request_id=request_id,
        )
        try:
            await self.app(scope, receive, send_with_request_id)
        except asyncio.CancelledError:
            cancelled = True
            raise
        except Exception as exc:
            if response_started:
                raise
            status_code = 500
            logger.error(
                json.dumps(
                    {
                        "event": "http.request.failed",
                        "request_id": request_id,
                        "method": method,
                        "path": path,
                        "exception_type": type(exc).__name__,
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                exc_info=(type(exc), exc, exc.__traceback__),
            )
            body = json.dumps(
                {
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "服务内部错误，请稍后重试",
                        "request_id": request_id,
                    }
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
            await send_with_request_id(
                {
                    "type": "http.response.start",
                    "status": 500,
                    "headers": [
                        (b"content-type", b"application/json; charset=utf-8"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send_with_request_id(
                {"type": "http.response.body", "body": body}
            )
        finally:
            log_event(
                logger,
                logging.INFO,
                "http.request.completed",
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=round((perf_counter() - started) * 1000, 3),
                cancelled=cancelled,
                request_id=request_id,
            )
            reset_request_id(token)
