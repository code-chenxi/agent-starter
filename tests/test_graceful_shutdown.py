"""Graceful shutdown: drain/cancel in-flight work, close resources.

Regression coverage for the audit finding that lifespan shutdown
only closed the owned repository: it returned immediately while
an agent turn was still running, and the model client and MCP
connections behind tool handlers were never closed at all.
"""

import asyncio
import json
import logging
import math

import httpx
import pytest
from pydantic import BaseModel

from app.core.config import Settings
from app.core.shutdown import (
    InFlightTracker,
    ServiceShuttingDownError,
    is_shutdown_cancelled,
)
from app.main import create_app
from app.mcp.bridge import McpToolBridge
from app.mcp.client import McpToolDefinition, McpToolResult
from app.models.base import (
    Message,
    ModelClient,
    ModelConfigurationError,
    ModelResponse,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.models.openai_compat import OpenAICompatibleClient
from app.observability.tracing import classify_failure
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec


class BlockingModel(ModelClient):
    mode = "mock"

    def __init__(self, events: list[str] | None = None) -> None:
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.events = events if events is not None else []
        self.closed = False

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        del messages, tools
        self.entered.set()
        await self.release.wait()
        self.events.append("model.generate.done")
        return ModelResponse(content="done")

    async def aclose(self) -> None:
        self.closed = True
        self.events.append("model.aclose")


class FakeMcpClient:
    def __init__(self) -> None:
        self.close_calls = 0

    async def list_tools(self):
        return [
            McpToolDefinition(
                name="search",
                description="Search.",
                input_schema={"type": "object", "properties": {}},
            )
        ]

    async def call_tool(self, name, arguments):
        return McpToolResult(tool_name=name, text="ok")

    async def close(self) -> None:
        self.close_calls += 1


def make_app(tmp_path, *, model=None, registry=None, repository=None,
             shutdown_timeout=30.0, api_token=None):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            knowledge_dir=str(tmp_path),
            shutdown_timeout_seconds=shutdown_timeout,
            api_token=api_token,
        ),
        model_client=model or MockModelClient(),
        tool_registry=registry,
        repository=repository,
    )


def http_client(application) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application),
        base_url="http://test",
    )


# --- tracker unit behavior -------------------------------------------


def test_tracker_drain_waits_for_in_flight_work_to_finish():
    async def exercise():
        tracker = InFlightTracker()
        release = asyncio.Event()
        finished = []

        async def work():
            async with tracker.track():
                await release.wait()
                finished.append(True)

        task = asyncio.create_task(work())
        await asyncio.sleep(0)
        assert tracker.in_flight == 1
        drain = asyncio.create_task(tracker.drain(5))
        await asyncio.sleep(0.05)
        assert not drain.done()  # still waiting on the run
        with pytest.raises(ServiceShuttingDownError):
            async with tracker.track():
                pass
        release.set()
        outcome = await drain
        await task
        return outcome, finished

    outcome, finished = asyncio.run(exercise())
    assert finished == [True]
    assert (outcome.in_flight, outcome.cancelled, outcome.abandoned) == (1, 0, 0)


def test_tracker_drain_cancels_after_grace_and_marks_task():
    async def exercise():
        tracker = InFlightTracker()
        seen = {}

        async def work():
            async with tracker.track():
                try:
                    await asyncio.Event().wait()
                except asyncio.CancelledError:
                    seen["shutdown"] = is_shutdown_cancelled()
                    raise

        task = asyncio.create_task(work())
        await asyncio.sleep(0)
        outcome = await tracker.drain(0.05)
        with pytest.raises(asyncio.CancelledError):
            await task
        return outcome, seen

    outcome, seen = asyncio.run(exercise())
    assert seen == {"shutdown": True}
    assert (outcome.in_flight, outcome.cancelled, outcome.abandoned) == (1, 1, 0)


def test_shutdown_mark_survives_track_exit_until_task_done():
    # Cancellation unwinds through handlers outside the tracked
    # section (the SSE adapter around a tracked stream); the
    # mark must still be visible there, then be cleaned up when
    # the task finishes so a reused id cannot false-positive.
    async def exercise():
        tracker = InFlightTracker()
        seen = {}

        async def work():
            try:
                async with tracker.track():
                    await asyncio.Event().wait()
            except asyncio.CancelledError:
                seen["outside_track"] = is_shutdown_cancelled()
                raise

        task = asyncio.create_task(work())
        await asyncio.sleep(0)
        await tracker.drain(0)
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0)
        seen["after_done"] = is_shutdown_cancelled(task)
        return seen

    assert asyncio.run(exercise()) == {
        "outside_track": True,
        "after_done": False,
    }


def test_tracker_drain_abandons_cancellation_ignoring_work():
    async def exercise():
        tracker = InFlightTracker()
        release = asyncio.Event()

        async def stubborn():
            async with tracker.track():
                while not release.is_set():
                    try:
                        await release.wait()
                    except asyncio.CancelledError:
                        continue

        task = asyncio.create_task(stubborn())
        await asyncio.sleep(0)
        outcome = await tracker.drain(0, cancel_settle_seconds=0.05)
        release.set()
        await asyncio.wait_for(task, 1)
        return outcome

    outcome = asyncio.run(exercise())
    assert (outcome.cancelled, outcome.abandoned) == (1, 1)


def test_tracker_nested_sections_count_once():
    async def exercise():
        tracker = InFlightTracker()
        async with tracker.track():
            async with tracker.track():
                assert tracker.in_flight == 1
            assert tracker.in_flight == 1
        assert tracker.in_flight == 0
        outcome = await tracker.drain(0)
        assert outcome.in_flight == 0

    asyncio.run(exercise())


# --- settings ---------------------------------------------------------


@pytest.mark.parametrize(
    "value", [True, -1, 301, math.nan, math.inf, "30", None]
)
def test_shutdown_timeout_validation_rejects_bad_values(value):
    with pytest.raises(ValueError, match="shutdown_timeout_seconds"):
        Settings(shutdown_timeout_seconds=value)


def test_shutdown_timeout_env_parsing():
    assert Settings().shutdown_timeout_seconds == 30.0
    settings = Settings.from_env(
        {"AGENT_SHUTDOWN_TIMEOUT_SECONDS": "0"}
    )
    assert settings.shutdown_timeout_seconds == 0.0
    with pytest.raises(ValueError):
        Settings.from_env({"AGENT_SHUTDOWN_TIMEOUT_SECONDS": "9999"})
    with pytest.raises(ValueError):
        Settings.from_env({"AGENT_SHUTDOWN_TIMEOUT_SECONDS": "soon"})


# --- lifespan integration --------------------------------------------


def test_lifespan_waits_for_run_then_closes_resources(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    events: list[str] = []

    async def exercise():
        model = BlockingModel(events)
        fake_mcp = FakeMcpClient()
        registry = ToolRegistry()
        bridge = await McpToolBridge.discover(fake_mcp)
        bridge.register(registry)
        application = make_app(
            tmp_path, model=model, registry=registry,
            shutdown_timeout=5,
        )
        async with application.router.lifespan_context(application):
            async with http_client(application) as client:
                request = asyncio.create_task(
                    client.post("/agent", json={"text": "hi"})
                )
                await asyncio.wait_for(model.entered.wait(), 2)
                # Begin shutdown while the run is in flight: the
                # lifespan exit must wait for the grace period.
                shutdown = asyncio.create_task(
                    application.state.in_flight_tracker.drain(5)
                )
                await asyncio.sleep(0.05)
                assert not shutdown.done()
                assert not model.closed
                assert fake_mcp.close_calls == 0
                model.release.set()
                response = await asyncio.wait_for(request, 2)
                outcome = await shutdown
                assert response.status_code == 200
                assert outcome.cancelled == 0
        return model, fake_mcp

    model, fake_mcp = asyncio.run(exercise())
    # Resources closed only after the run finished.
    assert events == ["model.generate.done", "model.aclose"]
    assert fake_mcp.close_calls == 1
    assert '"event":"shutdown.started"' in caplog.text
    assert '"event":"shutdown.complete"' in caplog.text
    assert '"in_flight":1' in caplog.text


@pytest.mark.parametrize("grace", [0, 0.05])
def test_lifespan_cancels_run_past_grace_and_terminalizes(
    tmp_path, grace
):
    async def exercise():
        model = BlockingModel()
        fake_mcp = FakeMcpClient()
        registry = ToolRegistry()
        bridge = await McpToolBridge.discover(fake_mcp)
        bridge.register(registry)
        repository = SQLiteRepository(str(tmp_path / "agent.db"))
        application = make_app(
            tmp_path, model=model, registry=registry,
            repository=repository, shutdown_timeout=grace,
        )
        async with application.router.lifespan_context(application):
            async with http_client(application) as client:
                request = asyncio.create_task(
                    client.post("/agent", json={"text": "hi"})
                )
                await asyncio.wait_for(model.entered.wait(), 2)
            # Lifespan exit: grace expires, run is cancelled,
            # then MCP/model close.  The injected repository is
            # caller-owned and stays open for inspection.
        with pytest.raises(asyncio.CancelledError):
            await request
        tasks = repository.list_task_summaries(limit=10, offset=0)[0]
        return model, fake_mcp, tasks

    model, fake_mcp, tasks = asyncio.run(exercise())
    assert model.closed is True
    assert fake_mcp.close_calls == 1
    assert len(tasks) == 1
    assert tasks[0].status == "failed"
    # Not mislabelled as a client disconnect.
    assert tasks[0].error_code == "SERVICE_SHUTTING_DOWN"
    assert classify_failure("failed", "SERVICE_SHUTTING_DOWN") == (
        "service_shutdown"
    )


def test_new_work_refused_once_shutdown_begins(tmp_path):
    async def exercise():
        repository = SQLiteRepository(str(tmp_path / "agent.db"))
        application = make_app(tmp_path, repository=repository)
        async with application.router.lifespan_context(application):
            await application.state.in_flight_tracker.drain(0)
            async with http_client(application) as client:
                agent = await client.post(
                    "/agent", json={"text": "hi"}
                )
                stream = await client.post(
                    "/agent/stream", json={"text": "hi"}
                )
                knowledge = await client.post(
                    "/knowledge/query", json={"question": "hi?"}
                )
                reject = await client.post(
                    "/approvals/whatever/reject"
                )
                health = await client.get("/health")
        return agent, stream, knowledge, reject, health, repository

    agent, stream, knowledge, reject, health, repository = (
        asyncio.run(exercise())
    )
    for response in (agent, stream, knowledge, reject):
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "SERVICE_SHUTTING_DOWN"
    # Read-only liveness still answers; nothing was persisted.
    assert health.status_code == 200
    assert repository.list_task_summaries(limit=10, offset=0)[0] == []


def test_readiness_fails_once_shutdown_begins(tmp_path):
    # During the drain window dependencies still look healthy,
    # but new agent work is refused -- readiness must flip so
    # an orchestrator stops routing traffic here, while
    # liveness stays up (no restart loop).
    async def exercise():
        application = make_app(tmp_path)
        async with application.router.lifespan_context(application):
            async with http_client(application) as client:
                before = await client.get("/ready")
                await application.state.in_flight_tracker.drain(0)
                during = await client.get("/ready")
                health = await client.get("/health")
                agent = await client.post(
                    "/agent", json={"text": "hi"}
                )
        return before, during, health, agent

    before, during, health, agent = asyncio.run(exercise())
    assert before.status_code == 200
    assert before.json()["checks"]["shutdown"] == "ok"
    assert during.status_code == 503
    body = during.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["shutdown"] == "error"
    # Dependencies were fine; shutdown alone flipped readiness.
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["model"] == "ok"
    assert body["error"]["code"] == "NOT_READY"
    assert health.status_code == 200
    assert agent.status_code == 503
    assert agent.json()["error"]["code"] == "SERVICE_SHUTTING_DOWN"


def test_readiness_shutdown_still_behind_auth(tmp_path):
    # Auth runs outside the readiness answer: an unauthenticated
    # probe during shutdown gets 401, not the readiness state.
    async def exercise():
        application = make_app(tmp_path, api_token="probe-token")
        async with application.router.lifespan_context(application):
            await application.state.in_flight_tracker.drain(0)
            async with http_client(application) as client:
                anonymous = await client.get("/ready")
                authed = await client.get(
                    "/ready",
                    headers={
                        "Authorization": "Bearer probe-token"
                    },
                )
                health = await client.get("/health")
        return anonymous, authed, health

    anonymous, authed, health = asyncio.run(exercise())
    assert anonymous.status_code == 401
    assert authed.status_code == 503
    assert authed.json()["checks"]["shutdown"] == "error"
    assert "probe-token" not in authed.text
    assert health.status_code == 200


def test_streaming_run_is_tracked_and_cancelled(tmp_path):
    async def exercise():
        model = BlockingModel()
        repository = SQLiteRepository(str(tmp_path / "agent.db"))
        application = make_app(
            tmp_path, model=model, repository=repository,
            shutdown_timeout=0.05,
        )
        frames: list[str] = []

        async def consume(client):
            async with client.stream(
                "POST", "/agent/stream", json={"text": "hi"}
            ) as response:
                async for line in response.aiter_lines():
                    frames.append(line)

        async with application.router.lifespan_context(application):
            async with http_client(application) as client:
                request = asyncio.create_task(consume(client))
                await asyncio.wait_for(model.entered.wait(), 2)
        # Lifespan exit cancelled the stream producer; the
        # response then ends instead of hanging.
        await asyncio.wait_for(request, 2)
        return repository, frames, application

    repository, frames, application = asyncio.run(exercise())
    tasks = repository.list_task_summaries(limit=10, offset=0)[0]
    assert len(tasks) == 1
    assert tasks[0].status == "failed"
    assert tasks[0].error_code == "SERVICE_SHUTTING_DOWN"
    # The client gets a terminal shape, not a bare EOF: the
    # same error/done pair as a refusal racing stream start.
    payloads = [
        json.loads(line[len("data: "):])
        for line in frames
        if line.startswith("data: ")
    ]
    errors = [
        payload["error"]
        for payload in payloads
        if "error" in payload
    ]
    assert [error["code"] for error in errors] == [
        "SERVICE_SHUTTING_DOWN"
    ]
    assert errors[0]["request_id"]
    dones = [payload for payload in payloads if "ok" in payload]
    assert len(dones) == 1
    assert dones[0]["ok"] is False
    assert dones[0]["reason"] == "service_shutting_down"
    assert dones[0]["request_id"] == errors[0]["request_id"]
    # The cancelled run counts exactly once as failed.
    runs = application.state.metrics.snapshot()["agent_runs"]
    assert runs["total"] == 1
    assert runs["failed"] == 1


class DeleteArguments(BaseModel):
    record_id: str


def test_approval_execution_is_tracked_and_cancelled(tmp_path):
    async def exercise():
        entered = asyncio.Event()
        release = asyncio.Event()

        async def delete(record_id: str) -> str:
            entered.set()
            await release.wait()
            return json.dumps({"record_id": record_id, "deleted": True})

        registry = ToolRegistry()
        registry.register(
            ToolSpec(
                name="delete_record",
                description="Delete a record after approval.",
                arguments_model=DeleteArguments,
                handler=delete,
                requires_approval=True,
                side_effect=True,
            )
        )
        repository = SQLiteRepository(str(tmp_path / "agent.db"))
        application = make_app(
            tmp_path, registry=registry, repository=repository,
            shutdown_timeout=0.05,
        )
        async with application.router.lifespan_context(application):
            async with http_client(application) as client:
                parked = await client.post(
                    "/agent", json={"text": "delete record-9"}
                )
                approval_id = parked.json()["approval_id"]
                approve = asyncio.create_task(
                    client.post(f"/approvals/{approval_id}/approve")
                )
                await asyncio.wait_for(entered.wait(), 2)
            # Lifespan exit cancels the approval execution.
        with pytest.raises(asyncio.CancelledError):
            await approve
        return repository, approval_id

    repository, approval_id = asyncio.run(exercise())
    approval = repository.get_approval(approval_id)
    assert approval is not None
    assert approval.status == "failed"
    task = repository.get_task(approval.task_id)
    assert task is not None
    assert task.status == "failed"
    assert task.error_code == "SERVICE_SHUTTING_DOWN"


def test_failing_close_does_not_skip_remaining_resources(
    tmp_path, caplog
):
    caplog.set_level(logging.WARNING)

    class ExplodingModel(MockModelClient):
        async def aclose(self) -> None:
            raise RuntimeError("secret detail must not be logged")

    async def exercise():
        closed = []
        registry = ToolRegistry()
        registry.add_shutdown_hook(lambda: closed.append("registry"))
        application = make_app(
            tmp_path, model=ExplodingModel(), registry=registry,
        )
        async with application.router.lifespan_context(application):
            pass
        return closed, application

    closed, application = asyncio.run(exercise())
    assert closed == ["registry"]
    # The internally owned repository still closed afterwards.
    assert application.state.repository._connection is None
    assert "shutdown.resource_close_failed" in caplog.text
    assert '"resource":"model_client"' in caplog.text
    assert "secret detail" not in caplog.text


# --- model client close contract --------------------------------------


def test_openai_client_owned_pool_reused_and_closed(monkeypatch):
    # The owned pool is a real httpx client and would read proxy
    # settings from the environment; keep the test hermetic.
    for name in ("http_proxy", "https_proxy", "all_proxy",
                 "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                 "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    async def exercise():
        client = OpenAICompatibleClient(
            api_key="test-key",
            base_url="https://example.invalid/v1",
            model_name="m",
        )
        first = client._client()
        assert client._client() is first  # one shared pool
        await client.aclose()
        assert first.is_closed
        await client.aclose()  # idempotent
        with pytest.raises(ModelConfigurationError):
            await client.generate([Message(role="user", content="hi")])

    asyncio.run(exercise())


def test_openai_client_injected_http_client_not_closed():
    async def exercise():
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {"content": "ok"},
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

        injected = httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        )
        client = OpenAICompatibleClient(
            api_key="test-key",
            base_url="https://example.invalid/v1",
            model_name="m",
            http_client=injected,
        )
        response = await client.generate(
            [Message(role="user", content="hi")]
        )
        assert response.content == "ok"
        await client.aclose()
        # Caller-owned: still open, but the model client itself
        # refuses further generation after close.
        assert not injected.is_closed
        with pytest.raises(ModelConfigurationError):
            await client.generate([Message(role="user", content="hi")])
        await injected.aclose()

    asyncio.run(exercise())


def test_mock_model_aclose_is_noop():
    asyncio.run(MockModelClient().aclose())


# --- registry hooks / MCP bridge --------------------------------------


def test_registry_hooks_reverse_order_isolated_and_idempotent(caplog):
    caplog.set_level(logging.WARNING)

    async def exercise():
        order = []
        registry = ToolRegistry()

        async def first():
            order.append("first")

        def exploding():
            order.append("exploding")
            raise RuntimeError("hook secret")

        async def last():
            order.append("last")

        registry.add_shutdown_hook(first)
        registry.add_shutdown_hook(exploding)
        registry.add_shutdown_hook(last)
        registry.add_shutdown_hook(last)  # same callable: deduped
        await registry.aclose()
        await registry.aclose()  # idempotent, hooks run once
        return order

    order = asyncio.run(exercise())
    assert order == ["last", "exploding", "first"]
    assert "tool_registry.shutdown_hook.failed" in caplog.text
    assert "hook secret" not in caplog.text


def test_mcp_bridge_registers_close_once_per_client():
    async def exercise():
        fake = FakeMcpClient()
        registry = ToolRegistry()
        bridge = await McpToolBridge.discover(fake)
        bridge.register(registry, prefix="a_")
        bridge2 = await McpToolBridge.discover(fake)
        bridge2.register(registry, prefix="b_")
        await registry.aclose()
        assert fake.close_calls == 1
        await bridge.aclose()
        assert fake.close_calls == 2

    asyncio.run(exercise())


def test_openapi_documents_shutdown_503(tmp_path):
    application = make_app(tmp_path)
    spec = application.openapi()
    for path in ("/agent", "/agent/stream", "/knowledge/query",
                 "/approvals/{approval_id}/approve",
                 "/approvals/{approval_id}/reject"):
        operation = spec["paths"][path]["post"]
        description = operation["responses"]["503"]["description"]
        assert "SERVICE_SHUTTING_DOWN" in description, path
