"""OpenAPI documentation metadata for the public API.

Everything here is documentation only: the error models appear
exclusively in route ``responses=`` declarations (never as a
filtering ``response_model``), and the bearer security scheme is
injected into the generated schema to describe the middleware
gate in :mod:`app.core.auth`.  Neither changes routing, status
codes, or payloads at runtime.

The documented error shape is the uniform envelope every error
path actually returns (see :mod:`app.core.error_handlers` and
``ErrorSpec.to_envelope``)::

    {"error": {"code": "...", "message": "...",
               "request_id": "..."}}

Validation failures add a ``details`` list inside ``error``.
This replaces FastAPI's auto-generated ``HTTPValidationError``
schema, which never matched the wire format.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, Field

# Name of the declared scheme in components.securitySchemes and
# in each protected operation's security requirement.  It is a
# documentation label only; the middleware reads the
# Authorization header directly.
SECURITY_SCHEME_NAME = "ApiToken"

# The one operation that never requires the token, mirroring
# PUBLIC_PATHS in app.core.auth.
PUBLIC_OPERATION = ("get", "/health")

API_DESCRIPTION = """\
Single-agent service: chat turns with tool calling and human
approval for side-effecting tools, conversation/task/approval
history, knowledge-base (RAG) queries, and operator endpoints.

## Authentication

Authentication is optional and off by default. When the operator
sets `AGENT_API_TOKEN`, every route except `GET /health`
(including `/docs` and `/openapi.json`) requires the header
`Authorization: Bearer <token>`; this schema then declares the
`ApiToken` bearer scheme on those operations so Swagger UI's
Authorize button and generated clients can present it. With no
token configured the API is open (local workflow) and no
security requirement is declared. It is one shared operator
token, not per-user identity: there are no roles or scopes.

When `AGENT_RATE_LIMIT_PER_MINUTE` is configured, requests
(except `GET /health`) over the limit get `429 RATE_LIMITED`
with a `Retry-After` header.

## Errors

Every error response uses one envelope:
`{"error": {"code", "message", "request_id"}}`, where `code` is
the stable machine-readable identifier documented per operation
and `request_id` correlates with the `x-request-id` response
header and server logs. Request-validation failures (`422
VALIDATION_ERROR`) add `error.details`, a list of
`{location, message, type}` entries. The streaming endpoint
reports mid-stream failures as SSE `error` events carrying the
same `code`/`message`/`request_id` fields instead of an HTTP
error status.

## Pagination

List and detail collections are bounded pages. Responses carry
`*_total` and `*_truncated` markers so a page is never mistaken
for the complete collection; page with `limit`/`offset`
parameters where offered.
"""

OPENAPI_TAGS: list[dict[str, str]] = [
    {
        "name": "operations",
        "description": (
            "Liveness/readiness probes and runtime metrics for "
            "operators and orchestrators."
        ),
    },
    {
        "name": "agent",
        "description": (
            "Run one agent turn, synchronously or as a "
            "Server-Sent Events stream. Side-effecting tool "
            "calls park for human approval instead of running."
        ),
    },
    {
        "name": "conversations",
        "description": (
            "Create, list, inspect, rename, export, and delete "
            "conversations and their message/task history."
        ),
    },
    {
        "name": "knowledge",
        "description": (
            "Status and retrieval-augmented queries over the "
            "local Markdown knowledge base."
        ),
    },
    {
        "name": "tasks",
        "description": (
            "Inspect agent tasks across conversations, "
            "including per-task traces with cost estimates."
        ),
    },
    {
        "name": "approvals",
        "description": (
            "List, inspect, approve, and reject parked "
            "side-effecting tool calls."
        ),
    },
    {
        "name": "tools",
        "description": (
            "Discover the tools the agent may call, their "
            "parameter schemas, and approval/side-effect flags."
        ),
    },
]


class ErrorDetail(BaseModel):
    """The ``error`` object inside every error envelope."""

    code: str = Field(
        description=(
            "Stable machine-readable error code, e.g. "
            "`CONVERSATION_NOT_FOUND`."
        ),
        examples=["CONVERSATION_NOT_FOUND"],
    )
    message: str = Field(
        description="Human-readable error message.",
        examples=["会话不存在"],
    )
    request_id: str = Field(
        description=(
            "Correlation id matching the `x-request-id` "
            "response header and server logs."
        ),
        examples=["req-0123456789abcdef"],
    )


class ErrorResponse(BaseModel):
    """Uniform error envelope returned by every error path."""

    error: ErrorDetail


class ValidationErrorItem(BaseModel):
    """One field-level validation failure."""

    location: str = Field(
        description=(
            "Dotted location of the invalid input, e.g. "
            "`body.text` or `query.limit`."
        ),
        examples=["body.text"],
    )
    message: str = Field(
        description="Why the value was rejected.",
        examples=["String should have at least 1 character"],
    )
    type: str = Field(
        description="Validator error type identifier.",
        examples=["string_too_short"],
    )


class ValidationErrorDetail(ErrorDetail):
    details: list[ValidationErrorItem] = Field(
        description="Per-field validation failures."
    )


class ValidationErrorResponse(BaseModel):
    """422 envelope: the uniform error plus field details."""

    error: ValidationErrorDetail


class NotReadyResponse(BaseModel):
    """503 readiness payload: check statuses plus the envelope.

    Unlike other errors, the not-ready body also carries the
    per-check status words an operator needs to act on; it never
    contains paths, URLs, model names, keys, or counts.
    """

    status: str = Field(
        description="Always `not_ready` in this response.",
        examples=["not_ready"],
    )
    mode: str = Field(
        description="Effective model mode (`mock` or `real`).",
        examples=["mock"],
    )
    checks: dict[str, str] = Field(
        description=(
            "Per-check status words for `database`, `model`, "
            "and `knowledge`."
        ),
        examples=[
            {
                "database": "ok",
                "model": "ok",
                "knowledge": "unavailable",
            }
        ],
    )
    error: ErrorDetail


def error_responses(
    extra: dict[int, str] | None = None,
    *,
    protected: bool = True,
    validation: bool = False,
    body: bool = False,
) -> dict[int | str, dict[str, Any]]:
    """Build a route ``responses=`` mapping for error statuses.

    ``extra`` maps a status code to a description naming the
    stable error code(s) that operation can return with it;
    the model is the uniform :class:`ErrorResponse` unless the
    caller overrides the entry afterwards.  ``protected`` adds
    the conditional middleware rejections (401 only when a
    token is configured, 429 only when rate limiting is
    configured), ``validation`` the 422 envelope for operations
    with validated input, and ``body`` the 413 request-size
    limit for operations accepting a request body.  Every
    operation can additionally fail with a generic 500.
    """
    responses: dict[int | str, dict[str, Any]] = {}
    if protected:
        responses[401] = {
            "model": ErrorResponse,
            "description": (
                "Missing or invalid bearer token "
                "(`UNAUTHORIZED`). Only when `AGENT_API_TOKEN` "
                "is configured; see Authentication above."
            ),
        }
        responses[429] = {
            "model": ErrorResponse,
            "description": (
                "Rate limit exceeded (`RATE_LIMITED`, with a "
                "`Retry-After` header). Only when "
                "`AGENT_RATE_LIMIT_PER_MINUTE` is configured."
            ),
        }
    if body:
        responses[413] = {
            "model": ErrorResponse,
            "description": (
                "Request body over the size limit "
                "(`REQUEST_BODY_TOO_LARGE`); the handler "
                "never runs."
            ),
        }
    if validation:
        responses[422] = {
            "model": ValidationErrorResponse,
            "description": (
                "Request validation failed "
                "(`VALIDATION_ERROR`); `error.details` lists "
                "the offending fields."
            ),
        }
    for status_code, description in (extra or {}).items():
        responses[status_code] = {
            "model": ErrorResponse,
            "description": description,
        }
    responses.setdefault(
        500,
        {
            "model": ErrorResponse,
            "description": (
                "Unexpected internal error (`INTERNAL_ERROR`); "
                "details are only in server logs, correlated "
                "by `request_id`."
            ),
        },
    )
    return responses


def install_openapi_security(
    application: FastAPI,
    *,
    api_token_configured: bool,
) -> None:
    """Fix up the generated schema to match the wire format.

    Two documentation-only corrections.  First, FastAPI
    auto-adds a 422 ``HTTPValidationError`` response to every
    operation with parameters; that shape is never returned
    (validation failures use the uniform envelope), so
    auto-generated entries are removed wherever the route did
    not explicitly declare its 422, and the orphaned schemas
    are dropped.  Second, the token gate is middleware, not a
    FastAPI dependency, so FastAPI cannot discover it: when a
    token is configured, the schema gains an ``http``/``bearer``
    scheme and every operation except ``GET /health`` requires
    it, which is what makes Swagger UI's Authorize button (and
    generated clients) able to call the protected API.  With
    no token configured no security is declared, matching the
    open local workflow.  The middleware makes the same
    decisions with or without this declaration.
    """

    def custom_openapi() -> dict[str, Any]:
        if application.openapi_schema is not None:
            return application.openapi_schema
        schema = get_openapi(
            title=application.title,
            version=application.version,
            description=application.description,
            routes=application.routes,
            tags=application.openapi_tags,
        )
        for operations in schema.get("paths", {}).values():
            for operation in operations.values():
                responses = operation.get("responses", {})
                auto_422 = (
                    responses.get("422", {})
                    .get("content", {})
                    .get("application/json", {})
                    .get("schema", {})
                    .get("$ref", "")
                )
                if auto_422.endswith("/HTTPValidationError"):
                    del responses["422"]
        schemas = schema.get("components", {}).get("schemas", {})
        # Only operation references count: the orphaned
        # HTTPValidationError definition itself references
        # ValidationError, which must not keep either alive.
        serialized = json.dumps(schema.get("paths", {}))
        for orphan in ("HTTPValidationError", "ValidationError"):
            if f"#/components/schemas/{orphan}\"" not in serialized:
                schemas.pop(orphan, None)
        if api_token_configured:
            components = schema.setdefault("components", {})
            schemes = components.setdefault("securitySchemes", {})
            schemes[SECURITY_SCHEME_NAME] = {
                "type": "http",
                "scheme": "bearer",
                "description": (
                    "Shared operator token configured via "
                    "`AGENT_API_TOKEN`. Required on every route "
                    "except `GET /health` while configured."
                ),
            }
            for path, operations in schema.get(
                "paths", {}
            ).items():
                for method, operation in operations.items():
                    if (method, path) == PUBLIC_OPERATION:
                        # Explicitly public even though
                        # siblings require the token.
                        operation["security"] = []
                    else:
                        operation["security"] = [
                            {SECURITY_SCHEME_NAME: []}
                        ]
        application.openapi_schema = schema
        return schema

    application.openapi = custom_openapi  # type: ignore[method-assign]
