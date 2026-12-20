"""Structured-log correlation: request_id + task_id, no argument content.

The chain under test is the one an operator follows when a run
misbehaves: HTTP request -> agent run -> model retry -> tool
execution -> approval parking -> approval decision.  Every event
on that chain must carry the run's ``request_id`` and the
persisted ``task_id`` (the decision request's own id for the
decision itself), and none of them may carry tool argument
names or values, handler exception messages, or credentials.
"""

import asyncio
import json
import logging
import threading

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.execution import AgentExecutionStore
from app.agent.service import AgentService
from app.approvals.service import ApprovalService
from app.core.config import Settings
from app.main import create_app
from app.models.base import ModelResponse, ToolCall
from app.models.openai_compat import OpenAICompatibleClient
from app.observability.context import (
    bind_request_id,
    bind_task_id,
    get_request_id,
    get_task_id,
)
from app.observability.logging import log_event
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec, build_default_registry

SECRET = "secret-argument-value-65"


class SecretArguments(BaseModel):
    token_value: str


class ScriptedModel:
    def __init__(self, items):
        self.items = list(items)

    async def generate(self, messages, tools=None):
        del messages, tools
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def structured_events(caplog):
    events = []
    for record in caplog.records:
        message = record.getMessage()
        if message.startswith("{"):
            try:
                events.append(json.loads(message))
            except json.JSONDecodeError:
                pass
    return events


def events_named(caplog, name):
    return [event for event in structured_events(caplog) if event["event"] == name]


def test_log_event_injects_bound_ids_and_redacts_sensitive_fields(caplog):
    logger = logging.getLogger("test.log_correlation")
    with caplog.at_level(logging.INFO, logger="test.log_correlation"):
        with bind_request_id("bound-request"), bind_task_id("bound-task"):
            log_event(
                logger,
                logging.INFO,
                "probe.bound",
                argument_count=2,
                prompt_tokens=11,
                token_count=3,
                arguments={"token_value": SECRET},
                nested={"access_token": SECRET, "ok": "visible"},
                decided_by="api-token:fingerprint",
                ratio=float("inf"),
                payload=object(),
            )
            # An explicit id wins; an explicit empty id falls
            # back to the bound context instead of logging null.
            log_event(
                logger,
                logging.INFO,
                "probe.explicit",
                request_id="explicit-request",
                task_id="",
            )
        log_event(logger, logging.INFO, "probe.unbound")

    bound, explicit, unbound = structured_events(caplog)
    assert bound["request_id"] == "bound-request"
    assert bound["task_id"] == "bound-task"
    assert bound["argument_count"] == 2
    assert bound["prompt_tokens"] == 11
    assert bound["token_count"] == 3
    assert bound["arguments"] == "[redacted]"
    assert bound["nested"] == {"access_token": "[redacted]", "ok": "visible"}
    assert bound["decided_by"] == "[redacted]"
    assert bound["ratio"] is None
    assert bound["payload"] == "<object>"
    assert explicit["request_id"] == "explicit-request"
    assert explicit["task_id"] == "bound-task"
    assert "request_id" not in unbound
    assert "task_id" not in unbound
    assert SECRET not in caplog.text
    # Bindings restore after the block.
    assert get_request_id() is None
    assert get_task_id() is None


@pytest.mark.parametrize("orchestrator", ["manual", "langgraph"])
def test_persisted_run_logs_carry_request_and_task_ids(caplog, orchestrator):
    caplog.set_level(logging.INFO)
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="calc-1",
                        name="calculator",
                        arguments={"expr": "6*7"},
                    )
                ]
            ),
            ModelResponse(content="42"),
        ]
    )
    repository = SQLiteRepository(":memory:")
    store = AgentExecutionStore(
        AgentService(
            model, build_default_registry(), orchestrator=orchestrator
        ),
        repository,
    )

    context, result = asyncio.run(
        store.run_turn("calc 6*7", f"run-{orchestrator}-1")
    )

    assert result.stopped_reason == "completed"
    for name in ("agent.tool.executed", "agent.run.finished"):
        (event,) = events_named(caplog, name)
        assert event["request_id"] == f"run-{orchestrator}-1"
        assert event["task_id"] == context.task_id
    (tool_event,) = events_named(caplog, "agent.tool.executed")
    assert tool_event["argument_count"] == 1
    assert "argument_keys" not in tool_event
    assert "6*7" not in caplog.text
    assert get_request_id() is None
    assert get_task_id() is None
    repository.close()


def test_model_retry_log_carries_run_and_task_ids(caplog):
    caplog.set_level(logging.INFO)
    calls = {"count": 0}

    def handler(request):
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(503, json={"error": {"message": SECRET}})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "recovered"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 1,
                    "completion_tokens": 1,
                    "total_tokens": 2,
                },
            },
        )

    async def exercise():
        http_client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        )
        client = OpenAICompatibleClient(
            api_key="test-placeholder",
            base_url="https://provider.example/v1",
            model_name="example-model",
            http_client=http_client,
            max_attempts=3,
            retry_backoff_seconds=0,
        )
        repository = SQLiteRepository(":memory:")
        store = AgentExecutionStore(
            AgentService(client, build_default_registry()), repository
        )
        try:
            # Programmatic run: no HTTP middleware bound the
            # explicit request id into the context.
            return await store.run_turn("hello", "retry-request-1")
        finally:
            await http_client.aclose()
            repository.close()

    context, result = asyncio.run(exercise())

    assert result.content == "recovered"
    (retry,) = events_named(caplog, "model.request.retrying")
    assert retry["request_id"] == "retry-request-1"
    assert retry["task_id"] == context.task_id
    assert SECRET not in caplog.text
    assert "test-placeholder" not in caplog.text


def _approval_store(handler):
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="delete_secret",
            description="Delete after approval.",
            arguments_model=SecretArguments,
            handler=handler,
            requires_approval=True,
            side_effect=True,
        )
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="delete-1",
                        name="delete_secret",
                        arguments={"token_value": SECRET},
                    )
                ]
            )
        ]
    )
    repository = SQLiteRepository(":memory:")
    store = AgentExecutionStore(AgentService(model, registry), repository)
    return store, ApprovalService(repository, registry), repository


def test_approval_park_and_decide_logs_correlate_without_arguments(caplog):
    caplog.set_level(logging.INFO)
    store, approvals, repository = _approval_store(
        lambda token_value: "deleted"
    )

    async def exercise():
        context, result = await store.run_turn("delete it", "park-request-1")
        assert result.stopped_reason == "approval_required"
        # Simulate the decision arriving as its own HTTP request.
        with bind_request_id("decision-request-1"):
            approval, _task = await approvals.approve(context.approval_id)
            repeated, _task = await approvals.approve(context.approval_id)
        return context, approval, repeated

    context, approval, repeated = asyncio.run(exercise())

    assert approval.status == repeated.status == "approved"
    (parked,) = events_named(caplog, "approval.parked")
    assert parked["request_id"] == "park-request-1"
    assert parked["task_id"] == context.task_id
    assert parked["approval_id"] == context.approval_id
    assert parked["tool"] == "delete_secret"
    assert parked["argument_count"] == 1
    # Exactly one decision log: the idempotent repeat does not
    # re-log, and its request id is the decision request's.
    (decided,) = events_named(caplog, "approval.decided")
    assert decided["request_id"] == "decision-request-1"
    assert decided["task_id"] == context.task_id
    assert decided["approval_id"] == context.approval_id
    assert decided["decision"] == "approve"
    assert decided["status"] == "approved"
    assert decided["argument_count"] == 1
    assert SECRET not in caplog.text
    assert "token_value" not in caplog.text
    assert get_task_id() is None
    repository.close()


def test_approval_reject_and_tool_failure_logs(caplog):
    caplog.set_level(logging.INFO)

    def failing(token_value: str) -> str:
        raise RuntimeError(f"handler saw {token_value}")

    store, approvals, repository = _approval_store(failing)

    async def exercise():
        context, _result = await store.run_turn("delete it", "park-request-2")
        with bind_request_id("decision-request-2"):
            approval, _task = await approvals.approve(context.approval_id)
        return context, approval

    context, approval = asyncio.run(exercise())

    assert approval.status == "failed"
    (failed,) = events_named(caplog, "approval.tool.failed")
    assert failed["request_id"] == "decision-request-2"
    assert failed["task_id"] == context.task_id
    assert failed["approval_id"] == context.approval_id
    assert failed["exception_type"] == "RuntimeError"
    (decided,) = events_named(caplog, "approval.decided")
    assert decided["status"] == "failed"
    assert decided["error_code"] == approval.error_code
    assert SECRET not in caplog.text
    repository.close()

    # Reject path: one decision log, repeats do not re-log.
    caplog.clear()
    store, approvals, repository = _approval_store(
        lambda token_value: "deleted"
    )

    async def reject_exercise():
        context, _result = await store.run_turn("delete it", "park-request-3")
        with bind_request_id("decision-request-3"):
            rejected, _task = approvals.reject(context.approval_id)
            repeated, _task = approvals.reject(context.approval_id)
        return context, rejected, repeated

    context, rejected, repeated = asyncio.run(reject_exercise())
    assert rejected.status == repeated.status == "rejected"
    (decided,) = events_named(caplog, "approval.decided")
    assert decided["request_id"] == "decision-request-3"
    assert decided["task_id"] == context.task_id
    assert decided["decision"] == "reject"
    assert decided["status"] == "rejected"
    assert SECRET not in caplog.text
    repository.close()


def test_http_approval_chain_logs_share_task_id(caplog):
    caplog.set_level(logging.INFO)
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:")
    )
    client = TestClient(application)

    parked_response = client.post(
        "/agent",
        headers={"X-Request-ID": "http-park-1"},
        json={"text": f"delete {SECRET}"},
    )
    assert parked_response.status_code == 200
    body = parked_response.json()
    approval_id = body["approval_id"]
    task_id = body["task_id"]

    decided_response = client.post(
        f"/approvals/{approval_id}/approve",
        headers={"X-Request-ID": "http-decision-1"},
    )
    assert decided_response.status_code == 200
    repeated = client.post(
        f"/approvals/{approval_id}/approve",
        headers={"X-Request-ID": "http-decision-2"},
    )
    assert repeated.status_code == 200

    (parked,) = events_named(caplog, "approval.parked")
    assert parked["request_id"] == "http-park-1"
    assert parked["task_id"] == task_id
    (decided,) = events_named(caplog, "approval.decided")
    assert decided["request_id"] == "http-decision-1"
    assert decided["task_id"] == task_id
    assert decided["approval_id"] == approval_id
    # The record id is a tool argument value: it appears in the
    # API response, never in a log line.
    assert SECRET not in caplog.text


def test_stream_logs_correlate_and_context_restores_on_cancel(caplog):
    caplog.set_level(logging.INFO)
    entered = asyncio.Event()

    class BlockingModel:
        async def generate(self, messages, tools=None):
            del messages, tools
            entered.set()
            await asyncio.Event().wait()

    repository = SQLiteRepository(":memory:")
    store = AgentExecutionStore(
        AgentService(BlockingModel(), build_default_registry()), repository
    )

    async def exercise():
        context = store.prepare("block", "stream-cancel-1")

        async def consume():
            async for _event in store.stream(
                context, "block", "stream-cancel-1"
            ):
                pass

        task = asyncio.create_task(consume())
        await asyncio.wait_for(entered.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        return context

    context = asyncio.run(exercise())

    (cancelled,) = events_named(caplog, "agent.run.cancelled")
    assert cancelled["request_id"] == "stream-cancel-1"
    assert cancelled["task_id"] == context.task_id
    assert get_request_id() is None
    assert get_task_id() is None
    repository.close()


def test_late_handler_completion_keeps_original_correlation(caplog):
    caplog.set_level(logging.INFO)
    release = threading.Event()
    finished = threading.Event()

    def slow(token_value: str) -> str:
        release.wait(timeout=5)
        finished.set()
        return "late"

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="slow_secret",
            description="Slow tool.",
            arguments_model=SecretArguments,
            handler=slow,
            timeout_seconds=0.01,
        )
    )
    model = ScriptedModel(
        [
            ModelResponse(
                tool_calls=[
                    ToolCall(
                        id="slow-1",
                        name="slow_secret",
                        arguments={"token_value": SECRET},
                    )
                ]
            ),
            ModelResponse(content="timed out, moving on"),
        ]
    )
    repository = SQLiteRepository(":memory:")
    store = AgentExecutionStore(AgentService(model, registry), repository)

    async def exercise():
        context, result = await store.run_turn("slow", "late-request-1")
        assert result.stopped_reason == "completed"
        # The run is over and its context restored before the
        # abandoned thread is released.
        assert get_task_id() is None
        release.set()
        async with asyncio.timeout(5):
            while not finished.is_set():
                await asyncio.sleep(0.01)
            await asyncio.sleep(0.05)
        return context

    context = asyncio.run(exercise())

    (timeout,) = events_named(caplog, "agent.tool.timeout")
    assert timeout["request_id"] == "late-request-1"
    assert timeout["task_id"] == context.task_id
    (late,) = events_named(caplog, "tool.handler.late_completion")
    assert late["request_id"] == "late-request-1"
    assert late["task_id"] == context.task_id
    assert late["tool"] == "slow_secret"
    assert late["outcome"] == "completed"
    assert SECRET not in caplog.text
    repository.close()
