import asyncio
import sqlite3
from dataclasses import dataclass, field

import pytest

from app.agent.execution import AgentExecutionStore
from app.agent.service import AgentService
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ToolSchema,
)
from app.persistence import PersistenceError, SQLiteRepository
from app.tools.registry import ToolRegistry


def run(coroutine):
    return asyncio.run(coroutine)


async def collect_stream(stream):
    return [event async for event in stream]


@dataclass
class ScriptedModel(ModelClient):
    responses: list[ModelResponse]
    mode: str = "mock"
    requests: list[list[Message]] = field(default_factory=list)

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.requests.append(list(messages))
        return self.responses.pop(0)


def _fail_completion_updates(database) -> None:
    """Inject a failure at the task update inside completion.

    The assistant message insert runs first in the same
    transaction, so this proves the insert rolls back with it.
    """
    connection = sqlite3.connect(database)
    try:
        connection.execute(
            """
            CREATE TRIGGER fail_completion_update
            BEFORE UPDATE ON agent_tasks
            WHEN NEW.status = 'completed'
            BEGIN
                SELECT RAISE(ABORT, 'injected completion failure');
            END
            """
        )
        connection.commit()
    finally:
        connection.close()


def _drop_completion_failure(database) -> None:
    connection = sqlite3.connect(database)
    try:
        connection.execute("DROP TRIGGER fail_completion_update")
        connection.commit()
    finally:
        connection.close()


def _running_task(repository: SQLiteRepository):
    conversation = repository.create_conversation("atomic")
    task = repository.create_task(
        conversation.id, "question", "request-atomic"
    )
    repository.mark_task_running(task.id)
    repository.add_message(conversation.id, "user", "question")
    return conversation, task


def _complete(repository, task_id, conversation_id):
    return repository.complete_task_with_message(
        task_id,
        conversation_id,
        output_text="answer",
        steps=[{"step": 1, "status": "completed"}],
        usage={"total_tokens": 3},
        model_calls=1,
    )


def _assistant_messages(repository, conversation_id):
    return [
        message
        for message in repository.list_messages(conversation_id)
        if message.role == "assistant"
    ]


def test_complete_with_message_success_and_idempotent_repeat(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = _running_task(repository)

    completed, changed = _complete(
        repository, task.id, conversation.id
    )

    assert changed is True
    assert completed.status == "completed"
    assert completed.output_text == "answer"
    assert completed.model_calls == 1
    assert completed.finished_at is not None
    assistants = _assistant_messages(repository, conversation.id)
    assert [message.content for message in assistants] == ["answer"]

    # Repeating completion must not duplicate the message.
    repeated, changed = _complete(
        repository, task.id, conversation.id
    )
    assert changed is False
    assert repeated.status == "completed"
    assert len(_assistant_messages(repository, conversation.id)) == 1
    repository.close()


def test_complete_with_message_failure_rolls_back_message(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation, task = _running_task(repository)
    _fail_completion_updates(database)

    with pytest.raises(PersistenceError):
        _complete(repository, task.id, conversation.id)

    # Nothing landed: no visible answer, task still running.
    assert _assistant_messages(repository, conversation.id) == []
    stored = repository.get_task(task.id)
    assert stored is not None
    assert stored.status == "running"
    assert stored.output_text is None

    # Retrying completion after the failure lands exactly once.
    _drop_completion_failure(database)
    completed, changed = _complete(
        repository, task.id, conversation.id
    )
    assert changed is True
    assert completed.status == "completed"
    assert len(_assistant_messages(repository, conversation.id)) == 1
    repository.close()


def test_complete_with_message_rejects_failed_and_mismatched(tmp_path):
    repository = SQLiteRepository(tmp_path / "agent.db")
    conversation, task = _running_task(repository)
    other = repository.create_conversation("other")

    with pytest.raises(PersistenceError):
        _complete(repository, task.id, other.id)
    with pytest.raises(PersistenceError):
        _complete(repository, "missing-task", conversation.id)
    assert _assistant_messages(repository, conversation.id) == []
    assert _assistant_messages(repository, other.id) == []

    repository.fail_task(
        task.id,
        error_code="INTERNAL_ERROR",
        error_message="boom",
    )
    with pytest.raises(PersistenceError):
        _complete(repository, task.id, conversation.id)
    assert _assistant_messages(repository, conversation.id) == []
    stored = repository.get_task(task.id)
    assert stored is not None
    assert stored.status == "failed"
    repository.close()


def _execution(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    model = ScriptedModel([ModelResponse(content="answer")])
    service = AgentService(model, ToolRegistry())
    return database, repository, model, AgentExecutionStore(
        service, repository
    )


def test_run_completion_failure_leaves_no_message_and_retries_once(
    tmp_path,
):
    database, repository, model, execution = _execution(tmp_path)
    context = execution.prepare("question", "request-run")
    _fail_completion_updates(database)

    with pytest.raises(PersistenceError):
        run(execution.run(context, "question", "request-run"))

    assert len(model.requests) == 1
    assert _assistant_messages(repository, context.conversation_id) == []
    task = repository.get_task(context.task_id)
    assert task is not None
    assert task.status == "running"

    _drop_completion_failure(database)
    completed, changed = repository.complete_task_with_message(
        context.task_id,
        context.conversation_id,
        output_text="answer",
        steps=[],
        usage={},
        model_calls=1,
    )
    assert changed is True
    assert completed.status == "completed"
    assert (
        len(_assistant_messages(repository, context.conversation_id))
        == 1
    )
    repository.close()


def test_stream_completion_failure_leaves_no_message_and_retries_once(
    tmp_path,
):
    database, repository, model, execution = _execution(tmp_path)
    context = execution.prepare("question", "request-stream")
    _fail_completion_updates(database)

    with pytest.raises(PersistenceError):
        run(
            collect_stream(
                execution.stream(context, "question", "request-stream")
            )
        )

    assert len(model.requests) == 1
    assert _assistant_messages(repository, context.conversation_id) == []
    task = repository.get_task(context.task_id)
    assert task is not None
    # Not half-completed and not marked failed: completion can be
    # retried, or restart reconciliation can fail the running task.
    assert task.status == "running"

    _drop_completion_failure(database)
    completed, changed = repository.complete_task_with_message(
        context.task_id,
        context.conversation_id,
        output_text="answer",
        steps=[],
        usage={},
        model_calls=1,
    )
    assert changed is True
    assert completed.status == "completed"
    assert (
        len(_assistant_messages(repository, context.conversation_id))
        == 1
    )
    repository.close()


@pytest.mark.parametrize("transport", ["run", "stream"])
def test_normal_completion_records_one_message(tmp_path, transport):
    _database, repository, _model, execution = _execution(tmp_path)
    context = execution.prepare("question", f"request-{transport}")

    if transport == "run":
        result = run(
            execution.run(context, "question", f"request-{transport}")
        )
        assert result.content == "answer"
    else:
        events = run(
            collect_stream(
                execution.stream(
                    context, "question", f"request-{transport}"
                )
            )
        )
        assert events[-1].type == "done"
        assert events[-1].data["ok"] is True

    task = repository.get_task(context.task_id)
    assert task is not None
    assert task.status == "completed"
    assert task.output_text == "answer"
    assistants = _assistant_messages(
        repository, context.conversation_id
    )
    assert [message.content for message in assistants] == ["answer"]
    repository.close()
