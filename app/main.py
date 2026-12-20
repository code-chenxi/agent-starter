"""FastAPI entry point for the Agent Starter application."""

from __future__ import annotations

import json
import logging
import math
import re
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.agent.service import AgentService
from app.agent.execution import (
    AgentExecutionStore,
    ConversationNotFoundError,
    ConversationTurnLocks,
)
from app.approvals import ApprovalNotFoundError, ApprovalService
from app.api.streaming import stream_with_disconnect
from app.core.auth import ApiTokenAuthMiddleware, decision_principal
from app.core.config import Settings
from app.core.error_handlers import register_error_handlers
from app.core.errors import (
    APPROVAL_NOT_FOUND,
    CONVERSATION_BUSY,
    CONVERSATION_NOT_FOUND,
    KNOWLEDGE_BASE_EMPTY,
    KNOWLEDGE_UNAVAILABLE,
    NOT_READY,
    PERSISTENCE_UNAVAILABLE,
    TASK_NOT_FOUND,
    model_error_spec,
)
from app.core.rate_limit import RateLimitMiddleware
from app.models.base import ModelClient, ModelClientError
from app.models.factory import build_model_client
from app.observability.context import get_request_id, normalize_request_id
from app.observability.metrics import MetricsMiddleware, MetricsRegistry
from app.observability.middleware import RequestContextMiddleware
from app.observability.tracing import CostPolicy, build_task_trace
from app.persistence import (
    ConversationBusyError,
    MAX_PAGINATION_OFFSET,
    PersistenceError,
    SQLiteRepository,
)
from app.rag import (
    KnowledgeBaseEmptyError,
    KnowledgeQueryRequest,
    KnowledgeUnavailableError,
    RagService,
)
from app.tools.registry import ToolRegistry, build_default_registry

logger = logging.getLogger(__name__)

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    conversation_id: str | None = Field(default=None, min_length=1, max_length=64)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value

    @field_validator("conversation_id")
    @classmethod
    def conversation_id_must_not_be_blank(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("conversation_id must not be blank")
        return value


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ConversationRename(BaseModel):
    # Same 200-character bound as creation, but a rename must name
    # an actual title: blank input is rejected instead of falling
    # back to the creation default.
    title: str = Field(max_length=200)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title must not be blank")
        return value


# Per-task step cap inside a conversation export.  Recorded steps
# are already bounded by the agent loop for current rows, but a
# legacy or hand-edited row must not make one export unbounded;
# ``steps_total``/``steps_truncated`` mark any cut explicitly.
EXPORT_MAX_STEPS_PER_TASK = 500


def _export_step_summary(step: dict, position: int) -> dict:
    """Summarize one recorded step for export, arguments excluded.

    Only outcome metadata survives: raw argument values, the
    bounded ``preview`` inside an oversized-arguments summary
    marker, tool results, and error messages are never copied.
    Malformed legacy fields degrade to ``None``/defaults instead
    of failing the whole export or echoing stored content.
    """
    arguments = step.get("arguments")
    argument_count = 0
    arguments_recorded_truncated = False
    if isinstance(arguments, dict):
        if arguments.get("__truncated__") is True:
            arguments_recorded_truncated = True
            recorded_count = arguments.get("argument_count")
            if (
                isinstance(recorded_count, int)
                and not isinstance(recorded_count, bool)
                and recorded_count >= 0
            ):
                argument_count = recorded_count
        else:
            argument_count = len(arguments)
    duration = step.get("duration_ms")
    if (
        not isinstance(duration, (int, float))
        or isinstance(duration, bool)
        or not math.isfinite(duration)
        or duration < 0
    ):
        duration = None
    step_number = step.get("step")
    if (
        not isinstance(step_number, int)
        or isinstance(step_number, bool)
        or step_number < 1
    ):
        step_number = position + 1

    def text_or_none(value: object) -> str | None:
        return value if isinstance(value, str) and value else None

    return {
        "step": step_number,
        "tool_call_id": text_or_none(step.get("tool_call_id")),
        "tool": text_or_none(step.get("tool")),
        "status": text_or_none(step.get("status")),
        "duration_ms": duration,
        "error_code": text_or_none(step.get("error_code")),
        "argument_count": argument_count,
        "arguments_recorded_truncated": (
            arguments_recorded_truncated
        ),
    }


def _export_task_summary(task: Any) -> dict:
    """Task summary for export: no step arguments or results."""
    steps = task.steps[:EXPORT_MAX_STEPS_PER_TASK]
    return {
        "id": task.id,
        "request_id": task.request_id,
        "status": task.status,
        "input_text": task.input_text,
        "output_text": task.output_text,
        "error_code": task.error_code,
        "model_calls": task.model_calls,
        "usage": task.usage,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
        "started_at": (
            task.started_at.isoformat() if task.started_at else None
        ),
        "finished_at": (
            task.finished_at.isoformat()
            if task.finished_at
            else None
        ),
        "steps": [
            _export_step_summary(step, position)
            for position, step in enumerate(steps)
        ],
        "steps_total": len(task.steps),
        "steps_truncated": len(steps) < len(task.steps),
    }


def create_app(
    settings: Settings | None = None,
    *,
    model_client: ModelClient | None = None,
    tool_registry: ToolRegistry | None = None,
    repository: SQLiteRepository | None = None,
    rag_service: RagService | None = None,
) -> FastAPI:
    active_settings = settings or Settings.from_env()
    active_model_client = model_client or build_model_client(active_settings)
    active_tool_registry = tool_registry or build_default_registry(
        default_timeout_seconds=active_settings.tool_timeout_seconds,
    )
    owns_repository = repository is None
    active_repository = repository or SQLiteRepository(
        active_settings.database_path,
        approval_ttl_seconds=active_settings.approval_ttl_seconds,
        idempotency_retention_seconds=(
            active_settings.idempotency_retention_seconds
        ),
    )
    active_rag_service = rag_service or RagService(
        active_settings.knowledge_path,
        active_model_client,
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        del application
        try:
            reconciled = active_repository.reconcile_interrupted_work()
        except PersistenceError:
            logger.error(
                json.dumps(
                    {
                        "event": "persistence.failed",
                        "operation": "reconcile_interrupted_work",
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                exc_info=True,
            )
        else:
            if any(reconciled.values()):
                logger.info(
                    json.dumps(
                        {
                            "event": "persistence.reconciled",
                            **reconciled,
                        },
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )
                )
        if active_settings.retention_days:
            # Opt-in retention sweep, after reconciliation so
            # work a previous process left interrupted is first
            # terminalized with a fresh timestamp and cannot be
            # pruned by this same startup.  Disabled by default
            # (AGENT_RETENTION_DAYS unset/0 installs no sweep).
            # A failure is logged and serving continues, like
            # reconciliation: history pruning must not take the
            # service down, and the transaction rolled back, so
            # nothing was half-deleted.
            try:
                pruned = active_repository.prune_terminal_history(
                    active_settings.retention_days
                )
            except PersistenceError:
                logger.error(
                    json.dumps(
                        {
                            "event": "persistence.failed",
                            "operation": "prune_terminal_history",
                        },
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ),
                    exc_info=True,
                )
            else:
                if any(pruned.values()):
                    logger.info(
                        json.dumps(
                            {
                                "event": "persistence.pruned",
                                "retention_days": (
                                    active_settings.retention_days
                                ),
                                **pruned,
                            },
                            ensure_ascii=False,
                            separators=(",", ":"),
                        )
                    )
        yield
        if owns_repository:
            active_repository.close()

    application = FastAPI(
        title="Agent Starter",
        version="0.12.0",
        lifespan=lifespan,
    )
    # One registry per process: counters reset on restart and
    # are not shared across workers (see app.observability.metrics).
    metrics = MetricsRegistry()
    application.add_middleware(RequestContextMiddleware)
    if active_settings.rate_limit_per_minute:
        # Added before the auth gate, so it runs inside it:
        # unauthenticated requests get 401 outermost and never
        # consume quota, while over-limit requests are rejected
        # before RequestContextMiddleware buffers the body.
        # A limit of 0 (the default) installs no limiter at all.
        application.add_middleware(
            RateLimitMiddleware,
            limit_per_minute=active_settings.rate_limit_per_minute,
            api_token=active_settings.api_token,
        )
    if active_settings.api_token:
        # Added last, so it runs outermost: unauthenticated
        # requests are rejected before their body is buffered.
        # Unset token (the default) installs no gate at all.
        application.add_middleware(
            ApiTokenAuthMiddleware,
            api_token=active_settings.api_token,
        )
    # Added last, so it runs outermost: 401/429 rejections are
    # counted alongside routed responses, and /health is counted
    # like any other path.  Only status + latency are recorded.
    application.add_middleware(MetricsMiddleware, registry=metrics)
    # Audit principal for approval decisions: the token
    # fingerprint when authentication is enabled, else anonymous.
    approval_decided_by = decision_principal(active_settings.api_token)
    register_error_handlers(application)
    application.state.settings = active_settings
    application.state.model_client = active_model_client
    application.state.tool_registry = active_tool_registry
    application.state.repository = active_repository
    application.state.rag_service = active_rag_service
    # One registry for the whole app: agent turns (streaming or
    # not) and approval execution on the same conversation are
    # serialized against each other, while different
    # conversations proceed in parallel.
    turn_locks = ConversationTurnLocks()
    application.state.turn_locks = turn_locks
    cost_policy = CostPolicy(
        prompt_per_million=active_settings.prompt_cost_per_million,
        completion_per_million=active_settings.completion_cost_per_million,
    )
    application.state.cost_policy = cost_policy
    application.state.metrics = metrics

    def log_persistence_failure(
        operation: str,
        exc: PersistenceError,
    ) -> None:
        logger.error(
            json.dumps(
                {
                    "event": "persistence.failed",
                    "request_id": get_request_id(),
                    "operation": operation,
                    "exception_type": type(exc).__name__,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ),
            exc_info=(type(exc), exc, exc.__traceback__),
        )

    def repository_call(operation: str, action: Callable[[], Any]) -> Any:
        try:
            return action()
        except PersistenceError as exc:
            log_persistence_failure(operation, exc)
            raise PERSISTENCE_UNAVAILABLE.to_http_exception() from None

    def raise_persistence_unavailable(
        operation: str,
        exc: PersistenceError,
    ) -> None:
        log_persistence_failure(operation, exc)
        raise PERSISTENCE_UNAVAILABLE.to_http_exception() from None

    @application.get("/health")
    def health() -> dict:
        # Liveness only: the process is up and routing.  This
        # stays the one public path so container health checks
        # keep working without a token; dependency state is
        # reported by /ready instead, so a broken dependency
        # stops traffic without restart-looping the container.
        return {
            "status": "ok",
            "mode": active_settings.effective_model_mode,
            "orchestrator": active_settings.orchestrator,
            "tools": active_tool_registry.names(),
        }

    @application.get("/ready")
    def ready() -> JSONResponse:
        # Readiness: can this instance serve traffic right now?
        # Unlike /health, auth and rate-limit middleware cover
        # this route like every non-health route (see
        # app.core.auth): it reports dependency state and the
        # knowledge check loads the index, so probes present the
        # Bearer token when one is configured; with no token
        # configured it is open like the rest of the local
        # workflow.  Only check names and status words are
        # reported -- never paths, URLs, the model name, keys,
        # or document counts.
        checks: dict[str, str] = {}

        try:
            # Rolled-back probe insert: proves the write path,
            # persists nothing (see SQLiteRepository).
            active_repository.check_writable()
        except Exception as exc:
            checks["database"] = "error"
            logger.error(
                json.dumps(
                    {
                        "event": "readiness.check_failed",
                        "request_id": get_request_id(),
                        "check": "database",
                        "exception_type": type(exc).__name__,
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                exc_info=(type(exc), exc, exc.__traceback__),
            )
        else:
            checks["database"] = "ok"

        # Configuration-only: the provider is never contacted,
        # so a provider outage cannot flap readiness (it
        # surfaces as per-request model errors instead).  An
        # explicit real mode actually serving the mock client
        # (missing-key fallback) is not ready -- the operator
        # asked for the real model; deliberate mock and auto
        # fallback are ready, as is an injected client whose
        # mode is a known one.
        client_mode = getattr(active_model_client, "mode", None)
        model_ok = client_mode in {"mock", "real"} and not (
            active_settings.model_mode == "real"
            and client_mode == "mock"
        )
        checks["model"] = "ok" if model_ok else "error"

        try:
            knowledge_status = active_rag_service.status().status
        except Exception as exc:
            knowledge_status = "unavailable"
            logger.error(
                json.dumps(
                    {
                        "event": "readiness.check_failed",
                        "request_id": get_request_id(),
                        "check": "knowledge",
                        "exception_type": type(exc).__name__,
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                exc_info=(type(exc), exc, exc.__traceback__),
            )
        # "empty" still serves chat and may be deliberate, so
        # only "unavailable" (documents exist but cannot be
        # loaded) fails readiness; the status word lets
        # operators alert on empty separately if they care.
        # Anything outside the known status words is reported
        # as unavailable rather than echoed.
        checks["knowledge"] = (
            knowledge_status
            if knowledge_status in {"ready", "empty", "unavailable"}
            else "unavailable"
        )

        is_ready = (
            checks["database"] == "ok"
            and checks["model"] == "ok"
            and checks["knowledge"] in {"ready", "empty"}
        )
        payload: dict[str, Any] = {
            "status": "ready" if is_ready else "not_ready",
            "mode": active_settings.effective_model_mode,
            "checks": checks,
        }
        if is_ready:
            return JSONResponse(payload)
        logger.warning(
            json.dumps(
                {
                    "event": "readiness.failed",
                    "request_id": get_request_id(),
                    "checks": checks,
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
        )
        # Uniform error envelope, plus the check statuses an
        # operator needs to act on; probes only read the 503.
        payload["error"] = NOT_READY.to_envelope(
            get_request_id() or normalize_request_id(None)
        )["error"]
        return JSONResponse(
            payload,
            status_code=NOT_READY.status_code,
        )

    @application.get("/metrics")
    def runtime_metrics() -> dict:
        # Aggregate counters only: no parameters, arguments,
        # tokens, or client addresses are ever recorded.  Auth
        # and rate-limit middleware cover this route like every
        # non-health route; this in-flight request is counted
        # after the snapshot, so it appears in the next one.
        return metrics.snapshot()

    @application.get("/tools")
    def list_tools() -> dict:
        # Discovery view of every registered tool, sorted by
        # name: description, parameter-schema summary, and the
        # approval/side-effect flags, so clients and operators
        # can see what the agent may call and what will park for
        # human approval without reading source.  MCP-bridged
        # tools are ordinary registry entries and appear with
        # the flags they were registered with.  Handler
        # internals (callable, argument-model class, timeout)
        # are never included; see ToolSpec.summary.  Auth and
        # rate-limit middleware cover this route like every
        # non-health route, so the tool inventory is not public
        # when a token is configured.
        tools = active_tool_registry.summaries()
        return {"tools": tools, "tools_total": len(tools)}

    @application.post("/conversations", status_code=201)
    def create_conversation(body: ConversationCreate) -> dict:
        conversation = repository_call(
            "create_conversation",
            lambda: active_repository.create_conversation(body.title),
        )
        return conversation.model_dump(mode="json")

    @application.get("/conversations")
    def list_conversations(
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0, le=MAX_PAGINATION_OFFSET),
        q: str | None = Query(default=None, max_length=200),
    ) -> list[dict]:
        # q is a literal title-substring filter (wildcards escaped
        # in the repository, term passed as a bound parameter);
        # blank q lists everything.  Pagination and ordering are
        # the same with or without the filter.
        conversations = repository_call(
            "list_conversations",
            lambda: active_repository.list_conversations(
                limit=limit,
                offset=offset,
                query=q,
            ),
        )
        return [
            conversation.model_dump(mode="json")
            for conversation in conversations
        ]

    @application.get("/conversations/{conversation_id}")
    def get_conversation(
        conversation_id: str,
        messages_limit: int = Query(default=500, ge=1, le=2000),
        messages_offset: int = Query(default=0, ge=0, le=MAX_PAGINATION_OFFSET),
        tasks_limit: int = Query(default=500, ge=1, le=2000),
        tasks_offset: int = Query(default=0, ge=0, le=MAX_PAGINATION_OFFSET),
    ) -> dict:
        # One snapshot read: metadata, pages, and totals describe
        # the same database state even if a rename, append, or
        # deletion lands concurrently (see the repository).
        snapshot = repository_call(
            "get_conversation_snapshot",
            lambda: active_repository.get_conversation_snapshot(
                conversation_id,
                messages_limit=messages_limit,
                messages_offset=messages_offset,
                tasks_limit=tasks_limit,
                tasks_offset=tasks_offset,
            ),
        )
        if snapshot is None:
            raise CONVERSATION_NOT_FOUND.to_http_exception()
        return {
            "conversation": snapshot.conversation.model_dump(
                mode="json"
            ),
            "messages": [
                message.model_dump(mode="json")
                for message in snapshot.messages
            ],
            # Explicit markers so a bounded page is never mistaken
            # for the complete history; page with limit/offset.
            "messages_total": snapshot.messages_total,
            "messages_truncated": (
                messages_offset + len(snapshot.messages)
                < snapshot.messages_total
            ),
            "tasks": [
                task.model_dump(mode="json")
                for task in snapshot.tasks
            ],
            "tasks_total": snapshot.tasks_total,
            "tasks_truncated": (
                tasks_offset + len(snapshot.tasks)
                < snapshot.tasks_total
            ),
        }

    @application.get("/conversations/{conversation_id}/export")
    def export_conversation(
        conversation_id: str,
        messages_limit: int = Query(default=500, ge=1, le=2000),
        messages_offset: int = Query(
            default=0, ge=0, le=MAX_PAGINATION_OFFSET
        ),
        tasks_limit: int = Query(default=500, ge=1, le=2000),
        tasks_offset: int = Query(
            default=0, ge=0, le=MAX_PAGINATION_OFFSET
        ),
        approvals_limit: int = Query(default=500, ge=1, le=2000),
        approvals_offset: int = Query(
            default=0, ge=0, le=MAX_PAGINATION_OFFSET
        ),
    ) -> JSONResponse:
        # Portable JSON archive of one conversation.  Redaction
        # policy: messages and task input/output are exported in
        # full (that is the conversation), but raw tool arguments,
        # argument-summary previews, tool results, step/approval
        # error messages, approval arguments/results, and the
        # decided_by audit principal are never included; steps
        # and approvals appear as outcome summaries only.  Every
        # collection is bounded with *_total/*_truncated markers,
        # so a page is never mistaken for a complete export.
        # Auth and rate-limit middleware cover this route like
        # every non-health route.
        # One snapshot read: metadata, pages, and totals describe
        # the same database state.  A concurrent deletion yields
        # either the complete pre-delete archive or the uniform
        # 404 below, never a partial mix, and lazy approval
        # expiry is applied before the metadata is read.
        snapshot = repository_call(
            "get_conversation_snapshot",
            lambda: active_repository.get_conversation_snapshot(
                conversation_id,
                messages_limit=messages_limit,
                messages_offset=messages_offset,
                tasks_limit=tasks_limit,
                tasks_offset=tasks_offset,
                approvals_limit=approvals_limit,
                approvals_offset=approvals_offset,
            ),
        )
        if snapshot is None:
            raise CONVERSATION_NOT_FOUND.to_http_exception()
        conversation = snapshot.conversation
        messages = snapshot.messages
        messages_total = snapshot.messages_total
        tasks = snapshot.tasks
        tasks_total = snapshot.tasks_total
        approvals = snapshot.approvals
        approvals_total = snapshot.approvals_total
        payload = {
            "export_version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "conversation": conversation.model_dump(mode="json"),
            "messages": [
                message.model_dump(mode="json")
                for message in messages
            ],
            "messages_total": messages_total,
            "messages_truncated": (
                messages_offset + len(messages) < messages_total
            ),
            "tasks": [_export_task_summary(task) for task in tasks],
            "tasks_total": tasks_total,
            "tasks_truncated": (
                tasks_offset + len(tasks) < tasks_total
            ),
            "approvals": [
                approval.model_dump(mode="json")
                for approval in approvals
            ],
            "approvals_total": approvals_total,
            "approvals_truncated": (
                approvals_offset + len(approvals) < approvals_total
            ),
            "redaction": {
                "tool_arguments_included": False,
                "tool_results_included": False,
                "approval_arguments_included": False,
                "approval_results_included": False,
                "decided_by_included": False,
            },
        }
        safe_id = re.sub(
            r"[^A-Za-z0-9._-]", "-", conversation.id
        ).strip("-.") or "conversation"
        return JSONResponse(
            payload,
            headers={
                "Content-Disposition": (
                    f'attachment; filename="conversation-{safe_id}.json"'
                ),
            },
        )

    @application.patch("/conversations/{conversation_id}")
    def rename_conversation(
        conversation_id: str,
        body: ConversationRename,
    ) -> dict:
        # Renaming bumps updated_at in the repository, so the
        # conversation moves to the front of the listing.  Auth
        # and rate-limit middleware cover this route like every
        # non-health route.
        conversation = repository_call(
            "rename_conversation",
            lambda: active_repository.rename_conversation(
                conversation_id,
                body.title,
            ),
        )
        if conversation is None:
            raise CONVERSATION_NOT_FOUND.to_http_exception()
        return conversation.model_dump(mode="json")

    @application.delete("/conversations/{conversation_id}")
    def delete_conversation(conversation_id: str) -> dict:
        # Irreversible: the conversation, its messages, tasks, and
        # approvals go in one transaction.  The repository refuses
        # with ConversationBusyError while a task is still active,
        # so a running turn or undecided approval is never deleted
        # out from under its own outcome.  Auth and rate-limit
        # middleware cover this route like every non-health route.
        try:
            deleted = active_repository.delete_conversation(
                conversation_id
            )
        except ConversationBusyError:
            raise CONVERSATION_BUSY.to_http_exception() from None
        except PersistenceError as exc:
            raise_persistence_unavailable("delete_conversation", exc)
            raise AssertionError("unreachable")
        if deleted is None:
            raise CONVERSATION_NOT_FOUND.to_http_exception()
        return {
            "deleted": True,
            "conversation_id": conversation_id,
            "deleted_counts": deleted,
        }

    @application.post("/agent")
    async def agent(req: AgentRequest) -> dict:
        service = AgentService(
            active_model_client,
            active_tool_registry,
            max_steps=active_settings.max_agent_steps,
            max_tool_calls_per_turn=(
                active_settings.max_tool_calls_per_turn
            ),
            max_tool_result_chars=active_settings.max_tool_result_chars,
            max_tool_argument_chars=(
                active_settings.max_tool_argument_chars
            ),
            orchestrator=active_settings.orchestrator,
        )
        execution = AgentExecutionStore(
            service,
            active_repository,
            turn_locks=turn_locks,
            metrics=metrics,
        )
        try:
            # run_turn holds the conversation lock from prepare
            # through completion, so a concurrent turn on the
            # same conversation queues instead of interleaving
            # its messages with this one.
            context, run_result = await execution.run_turn(
                req.text,
                get_request_id() or "",
                req.conversation_id,
            )
        except ConversationNotFoundError:
            raise CONVERSATION_NOT_FOUND.to_http_exception() from None
        except ConversationBusyError:
            # Another process (or a parked approval) already has
            # an active task in this conversation; nothing was
            # persisted for this request.
            raise CONVERSATION_BUSY.to_http_exception() from None
        except ModelClientError as exc:
            logger.warning(
                "Model call failed: mode=%s code=%s",
                active_settings.effective_model_mode,
                exc.code,
            )
            raise model_error_spec(exc).to_http_exception() from None
        except PersistenceError as exc:
            raise_persistence_unavailable("run_agent_execution", exc)
            raise AssertionError("unreachable")

        error = service.error_for(run_result)
        if error is not None:
            raise error.to_http_exception()
        payload = {
            **service.to_response(run_result),
            "conversation_id": context.conversation_id,
            "task_id": context.task_id,
        }
        if context.approval_id:
            approval = repository_call(
                "get_approval",
                lambda: active_repository.get_approval(context.approval_id or ""),
            )
            if approval is not None:
                payload["approval_id"] = approval.id
                payload["pending_action"] = {
                    "tool": approval.tool_name,
                    "arguments": approval.arguments,
                }
        return payload

    @application.post("/agent/stream")
    async def agent_stream(req: AgentRequest, request: Request) -> StreamingResponse:
        service = AgentService(
            active_model_client,
            active_tool_registry,
            max_steps=active_settings.max_agent_steps,
            max_tool_calls_per_turn=(
                active_settings.max_tool_calls_per_turn
            ),
            max_tool_result_chars=active_settings.max_tool_result_chars,
            max_tool_argument_chars=(
                active_settings.max_tool_argument_chars
            ),
            orchestrator=active_settings.orchestrator,
        )
        request_id = get_request_id() or ""
        execution = AgentExecutionStore(
            service,
            active_repository,
            turn_locks=turn_locks,
            metrics=metrics,
        )
        if req.conversation_id is not None:
            # stream_turn prepares inside the conversation lock
            # once iteration starts, which is after the response
            # has begun; validate existence up front so a missing
            # conversation still gets the 404 envelope instead of
            # an SSE error.  A conversation deleted between this
            # check and prepare surfaces as the same
            # CONVERSATION_NOT_FOUND code over SSE.
            conversation = repository_call(
                "get_conversation",
                lambda: active_repository.get_conversation(
                    req.conversation_id or ""
                ),
            )
            if conversation is None:
                raise CONVERSATION_NOT_FOUND.to_http_exception()

        return StreamingResponse(
            stream_with_disconnect(
                execution.stream_turn(
                    req.text,
                    request_id,
                    req.conversation_id,
                ),
                request,
                request_id=request_id,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    @application.get("/knowledge/status")
    def knowledge_status() -> dict:
        return active_rag_service.status().model_dump(mode="json")

    @application.post("/knowledge/query")
    async def knowledge_query(body: KnowledgeQueryRequest) -> dict:
        try:
            result = await active_rag_service.query(
                body.question,
                top_k=body.top_k,
            )
        except KnowledgeBaseEmptyError:
            raise KNOWLEDGE_BASE_EMPTY.to_http_exception() from None
        except KnowledgeUnavailableError:
            raise KNOWLEDGE_UNAVAILABLE.to_http_exception() from None
        except ModelClientError as exc:
            logger.warning(
                "Knowledge model call failed: mode=%s code=%s",
                active_settings.effective_model_mode,
                exc.code,
            )
            raise model_error_spec(exc).to_http_exception() from None
        return result.model_dump(mode="json")

    @application.get("/tasks")
    def list_tasks(
        status: Literal[
            "pending",
            "running",
            "awaiting_approval",
            "completed",
            "failed",
        ]
        | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(
            default=0, ge=0, le=MAX_PAGINATION_OFFSET
        ),
    ) -> dict:
        # Operator list across conversations, newest first, so
        # active and failed tasks are discoverable without
        # knowing a conversation or task id.  An unknown status
        # is a 422, never a silent unfiltered list.  Summaries
        # carry usage/model_calls/error_code and lifecycle
        # timestamps but exclude steps (raw tool arguments and
        # results), input/output full text, and the error
        # message: the repository query never reads those
        # columns.  Due pending approvals are lazily expired
        # before filtering/counting in the repository, so
        # status=awaiting_approval never shows a task whose
        # approval TTL has passed; it appears under failed
        # instead.  Auth and rate-limit middleware cover this
        # route like every non-health route.
        tasks, tasks_total = repository_call(
            "list_task_summaries",
            lambda: active_repository.list_task_summaries(
                status=status,
                limit=limit,
                offset=offset,
            ),
        )
        return {
            "tasks": [
                task.model_dump(mode="json") for task in tasks
            ],
            # Explicit markers so a bounded page is never
            # mistaken for the complete list; page with
            # limit/offset.
            "tasks_total": tasks_total,
            "tasks_truncated": (
                offset + len(tasks) < tasks_total
            ),
        }

    @application.get("/tasks/{task_id}")
    def get_task(task_id: str) -> dict:
        task = repository_call(
            "get_task",
            lambda: active_repository.get_task(task_id),
        )
        if task is None:
            raise TASK_NOT_FOUND.to_http_exception()
        return task.model_dump(mode="json")

    @application.get("/tasks/{task_id}/trace")
    def get_task_trace(task_id: str) -> dict:
        task = repository_call(
            "get_task_trace",
            lambda: active_repository.get_task(task_id),
        )
        if task is None:
            raise TASK_NOT_FOUND.to_http_exception()
        return build_task_trace(task, cost_policy).model_dump(mode="json")

    @application.get("/approvals")
    def list_approvals(
        status: Literal[
            "pending",
            "executing",
            "approved",
            "rejected",
            "failed",
        ]
        | None = Query(default=None),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(
            default=0, ge=0, le=MAX_PAGINATION_OFFSET
        ),
    ) -> dict:
        # Operator/audit list across conversations, newest
        # first, so pending approvals are discoverable without
        # knowing an id from the turn that parked them.  An
        # unknown status is a 422, never a silent unfiltered
        # list.  Summaries exclude raw tool arguments, the tool
        # result, and the error message (the repository query
        # never reads those columns); the decided_by audit
        # principal is included because it is only a token
        # fingerprint or "anonymous".  Due pending approvals
        # are lazily expired before filtering/counting in the
        # repository, so status=pending never shows an approval
        # whose TTL has passed.  Auth and rate-limit middleware
        # cover this route like every non-health route.
        approvals, approvals_total = repository_call(
            "list_approval_summaries",
            lambda: active_repository.list_approval_summaries(
                status=status,
                limit=limit,
                offset=offset,
            ),
        )
        return {
            "approvals": [
                approval.model_dump(mode="json")
                for approval in approvals
            ],
            # Explicit markers so a bounded page is never
            # mistaken for the complete list; page with
            # limit/offset.
            "approvals_total": approvals_total,
            "approvals_truncated": (
                offset + len(approvals) < approvals_total
            ),
        }

    @application.get("/approvals/{approval_id}")
    def get_approval(approval_id: str) -> dict:
        approval = repository_call(
            "get_approval",
            lambda: active_repository.get_approval(approval_id),
        )
        if approval is None:
            raise APPROVAL_NOT_FOUND.to_http_exception()
        return approval.model_dump(mode="json")

    @application.post("/approvals/{approval_id}/approve")
    async def approve_tool(approval_id: str) -> dict:
        try:
            service = ApprovalService(
                active_repository,
                active_tool_registry,
                max_tool_result_chars=(
                    active_settings.max_tool_result_chars
                ),
                max_tool_argument_chars=(
                    active_settings.max_tool_argument_chars
                ),
                metrics=metrics,
            )
            # Approval execution appends its assistant message to
            # the conversation, so it takes the same turn lock as
            # agent turns: it cannot interleave with a running
            # turn, and a concurrent approve queues and then
            # observes the decided outcome instead of a stale
            # executing snapshot.  The approval's conversation
            # never changes, so reading it before locking is safe.
            existing = active_repository.get_approval(approval_id)
            if existing is None:
                raise ApprovalNotFoundError(approval_id)
            async with turn_locks.hold(existing.conversation_id):
                approval, task = await service.approve(
                    approval_id,
                    decided_by=approval_decided_by,
                )
        except ApprovalNotFoundError:
            raise APPROVAL_NOT_FOUND.to_http_exception() from None
        except PersistenceError as exc:
            raise_persistence_unavailable("approve_tool", exc)
            raise AssertionError("unreachable")
        return {
            "approval": approval.model_dump(mode="json"),
            "task": task.model_dump(mode="json") if task else None,
        }

    @application.post("/approvals/{approval_id}/reject")
    def reject_tool(approval_id: str) -> dict:
        try:
            approval, task = ApprovalService(
                active_repository,
                active_tool_registry,
                metrics=metrics,
            ).reject(approval_id, decided_by=approval_decided_by)
        except ApprovalNotFoundError:
            raise APPROVAL_NOT_FOUND.to_http_exception() from None
        except PersistenceError as exc:
            raise_persistence_unavailable("reject_tool", exc)
            raise AssertionError("unreachable")
        return {
            "approval": approval.model_dump(mode="json"),
            "task": task.model_dump(mode="json") if task else None,
        }

    return application
