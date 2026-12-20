"""Concurrent turns on one conversation must not interleave.

Before per-conversation turn serialization, two concurrent
requests both persisted their user message up front and then
completed in model-latency order, producing history like
user/user/assistant(second)/assistant(first).  These tests use
a gated model client (the "first" call blocks until released)
so the interleaving window is deterministic.
"""

import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.agent.execution import AgentExecutionStore, ConversationTurnLocks
from app.agent.service import AgentService
from app.core.config import Settings
from app.main import create_app
from app.models.base import Message, ModelClient, ModelResponse, ToolSchema
from app.models.mock import MockModelClient
from app.persistence import SQLiteRepository
from app.tools.registry import ToolRegistry, ToolSpec, build_default_registry


class GatedModel(ModelClient):
    """Blocks the call whose text is "first" until released."""

    mode = "mock"

    def __init__(self) -> None:
        self.started: list[str] = []
        self.release_first = asyncio.Event()

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        text = messages[-1].content
        self.started.append(text)
        if text == "first":
            await self.release_first.wait()
        return ModelResponse(content=f"answer-{text}")


def make_store(repository, model, locks) -> AgentExecutionStore:
    # A fresh store per request, as the API layer builds them;
    # only the lock registry (and repository/model) is shared.
    service = AgentService(model, build_default_registry())
    return AgentExecutionStore(service, repository, turn_locks=locks)


def messages_of(repository, conversation_id) -> list[tuple[str, str]]:
    return [
        (message.role, message.content)
        for message in repository.list_messages(conversation_id)
    ]


async def wait_until(predicate) -> None:
    for _ in range(200):
        if predicate():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition was not reached")


def test_same_conversation_turns_are_serialized_in_request_order():
    async def scenario():
        repository = SQLiteRepository(":memory:")
        model = GatedModel()
        locks = ConversationTurnLocks()
        conversation = repository.create_conversation("chat")

        first = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "first", "request-1", conversation.id
            )
        )
        await wait_until(lambda: model.started == ["first"])
        second = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "second", "request-2", conversation.id
            )
        )
        await asyncio.sleep(0.05)

        # The queued turn has neither called the model nor
        # persisted its user message yet.
        assert model.started == ["first"]
        assert messages_of(repository, conversation.id) == [
            ("user", "first")
        ]

        model.release_first.set()
        await asyncio.gather(first, second)

        assert model.started == ["first", "second"]
        assert messages_of(repository, conversation.id) == [
            ("user", "first"),
            ("assistant", "answer-first"),
            ("user", "second"),
            ("assistant", "answer-second"),
        ]
        assert locks._locks == {}

    asyncio.run(scenario())


def test_stream_and_run_on_same_conversation_are_serialized():
    async def scenario():
        repository = SQLiteRepository(":memory:")
        model = GatedModel()
        locks = ConversationTurnLocks()
        conversation = repository.create_conversation("chat")

        async def consume_stream():
            return [
                event
                async for event in make_store(
                    repository, model, locks
                ).stream_turn("first", "request-1", conversation.id)
            ]

        stream_task = asyncio.create_task(consume_stream())
        await wait_until(lambda: model.started == ["first"])
        run_task = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "second", "request-2", conversation.id
            )
        )
        await asyncio.sleep(0.05)

        assert model.started == ["first"]
        assert messages_of(repository, conversation.id) == [
            ("user", "first")
        ]

        model.release_first.set()
        events, _ = await asyncio.gather(stream_task, run_task)

        assert events[-1].type == "done"
        assert events[-1].data["ok"] is True
        assert messages_of(repository, conversation.id) == [
            ("user", "first"),
            ("assistant", "answer-first"),
            ("user", "second"),
            ("assistant", "answer-second"),
        ]

    asyncio.run(scenario())


def test_different_conversations_still_run_in_parallel():
    async def scenario():
        repository = SQLiteRepository(":memory:")
        model = GatedModel()
        locks = ConversationTurnLocks()
        first_conversation = repository.create_conversation("one")
        second_conversation = repository.create_conversation("two")

        first = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "first", "request-1", first_conversation.id
            )
        )
        await wait_until(lambda: model.started == ["first"])

        # Completes while the other conversation's turn is
        # still blocked in the model call.
        await asyncio.wait_for(
            make_store(repository, model, locks).run_turn(
                "second", "request-2", second_conversation.id
            ),
            timeout=2,
        )
        assert messages_of(repository, second_conversation.id) == [
            ("user", "second"),
            ("assistant", "answer-second"),
        ]

        model.release_first.set()
        await first

    asyncio.run(scenario())


def test_queued_turn_cancelled_while_waiting_persists_nothing():
    async def scenario():
        repository = SQLiteRepository(":memory:")
        model = GatedModel()
        locks = ConversationTurnLocks()
        conversation = repository.create_conversation("chat")

        first = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "first", "request-1", conversation.id
            )
        )
        await wait_until(lambda: model.started == ["first"])
        queued = asyncio.create_task(
            make_store(repository, model, locks).run_turn(
                "second", "request-2", conversation.id
            )
        )
        await asyncio.sleep(0.05)
        queued.cancel()
        with pytest.raises(asyncio.CancelledError):
            await queued

        model.release_first.set()
        await first
        assert messages_of(repository, conversation.id) == [
            ("user", "first"),
            ("assistant", "answer-first"),
        ]

        # The lock is not wedged by the cancelled waiter.
        await asyncio.wait_for(
            make_store(repository, model, locks).run_turn(
                "third", "request-3", conversation.id
            ),
            timeout=2,
        )
        assert messages_of(repository, conversation.id)[-2:] == [
            ("user", "third"),
            ("assistant", "answer-third"),
        ]
        assert locks._locks == {}

    asyncio.run(scenario())


def test_api_same_conversation_requests_are_serialized():
    async def scenario():
        model = GatedModel()
        application = create_app(
            Settings(model_mode="mock", database_path=":memory:"),
            model_client=model,
        )
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            created = await client.post(
                "/conversations", json={"title": "chat"}
            )
            conversation_id = created.json()["id"]
            first = asyncio.create_task(
                client.post(
                    "/agent",
                    json={
                        "text": "first",
                        "conversation_id": conversation_id,
                    },
                )
            )
            await wait_until(lambda: model.started == ["first"])
            second = asyncio.create_task(
                client.post(
                    "/agent",
                    json={
                        "text": "second",
                        "conversation_id": conversation_id,
                    },
                )
            )
            await asyncio.sleep(0.05)
            assert model.started == ["first"]

            model.release_first.set()
            first_response, second_response = await asyncio.gather(
                first, second
            )
            assert first_response.status_code == 200
            assert second_response.status_code == 200

            detail = await client.get(
                f"/conversations/{conversation_id}"
            )
            assert [
                (message["role"], message["content"])
                for message in detail.json()["messages"]
            ] == [
                ("user", "first"),
                ("assistant", "answer-first"),
                ("user", "second"),
                ("assistant", "answer-second"),
            ]

    asyncio.run(scenario())


class DeleteArguments(BaseModel):
    record_id: str


def test_api_concurrent_approve_executes_once_and_both_see_decision():
    async def scenario():
        calls: list[str] = []
        handler_started = asyncio.Event()
        release_handler = asyncio.Event()

        async def delete(record_id: str) -> str:
            calls.append(record_id)
            handler_started.set()
            await release_handler.wait()
            return json.dumps(
                {"record_id": record_id, "deleted": True},
                separators=(",", ":"),
            )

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
        application = create_app(
            Settings(model_mode="mock", database_path=":memory:"),
            model_client=MockModelClient(),
            tool_registry=registry,
        )
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            parked = await client.post(
                "/agent", json={"text": "delete record-9"}
            )
            assert parked.status_code == 200
            approval_id = parked.json()["approval_id"]
            conversation_id = parked.json()["conversation_id"]

            first = asyncio.create_task(
                client.post(f"/approvals/{approval_id}/approve")
            )
            await wait_until(handler_started.is_set)
            second = asyncio.create_task(
                client.post(f"/approvals/{approval_id}/approve")
            )
            await asyncio.sleep(0.05)
            release_handler.set()
            first_response, second_response = await asyncio.gather(
                first, second
            )

            assert calls == ["record-9"]
            for response in (first_response, second_response):
                assert response.status_code == 200
                assert response.json()["approval"]["status"] == "approved"
                assert response.json()["task"]["status"] == "completed"

            detail = await client.get(
                f"/conversations/{conversation_id}"
            )
            assert [
                message["role"]
                for message in detail.json()["messages"]
            ] == ["user", "assistant"]

    asyncio.run(scenario())


def test_api_stream_missing_conversation_still_returns_404():
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        model_client=MockModelClient(),
    )
    with TestClient(application) as client:
        response = client.post(
            "/agent/stream",
            json={"text": "hello", "conversation_id": "missing-id"},
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
