"""Uniform HTTP error envelopes for the public API."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.observability.context import get_request_id, normalize_request_id
from app.observability.logging import log_event

logger = logging.getLogger(__name__)


def _request_id() -> str:
    return get_request_id() or normalize_request_id(None)


def _http_error(detail: Any, status_code: int) -> tuple[str, str]:
    if (
        isinstance(detail, dict)
        and isinstance(detail.get("code"), str)
        and isinstance(detail.get("message"), str)
    ):
        return detail["code"], detail["message"]
    if status_code == 404:
        return "NOT_FOUND", "请求的资源不存在"
    if status_code == 405:
        return "METHOD_NOT_ALLOWED", "不支持当前请求方法"
    if isinstance(detail, str) and detail:
        return f"HTTP_{status_code}", detail
    return f"HTTP_{status_code}", "请求失败"


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    del request
    request_id = _request_id()
    code, message = _http_error(exc.detail, exc.status_code)
    log_event(
        logger,
        logging.WARNING,
        "http.request.error",
        status_code=exc.status_code,
        code=code,
        request_id=request_id,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
            }
        },
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    del request
    request_id = _request_id()
    details = [
        {
            "location": ".".join(str(part) for part in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    log_event(
        logger,
        logging.INFO,
        "http.request.validation_failed",
        request_id=request_id,
        error_count=len(details),
    )
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "请求参数校验失败",
                "request_id": request_id,
                "details": details,
            }
        },
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    request_id = _request_id()
    event = {
        "event": "http.request.failed",
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "exception_type": type(exc).__name__,
    }
    logger.error(
        json.dumps(event, ensure_ascii=False, separators=(",", ":")),
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "服务内部错误，请稍后重试",
                "request_id": request_id,
            }
        },
    )


def register_error_handlers(application: FastAPI) -> None:
    application.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )
    application.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )
    application.add_exception_handler(Exception, unexpected_exception_handler)
