"""Streaming persistence failures keep the non-streaming classification.

A storage failure on ``/agent`` is HTTP 503 ``PERSISTENCE_ERROR``;
the same failure inside ``/agent/stream`` (prepare, completion,
or approval parking) used to surface as SSE ``INTERNAL_ERROR``,
so clients could not tell a transient storage outage from an
internal bug.  Fault injection uses SQLite triggers, mirroring
``test_prepare_atomicity.py``.
"""

import json
import sqlite3

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import SQLiteRepository


def make_app(tmp_path, trigger_sql):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    # Initialize the schema before installing the trigger.
    assert repository.list_conversations() == []
    connection = sqlite3.connect(database)
    try:
        connection.execute(trigger_sql)
        connection.commit()
    finally:
        connection.close()
    application = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
        repository=repository,
    )
    return repository, application


def sse_events(text):
    events = []
    for block in text.strip().split("\n\n"):
        lines = block.splitlines()
        event_type = next(
            line.removeprefix("event: ")
            for line in lines
            if line.startswith("event: ")
        )
        data = json.loads(
            next(
                line.removeprefix("data: ")
                for line in lines
                if line.startswith("data: ")
            )
        )
        events.append((event_type, data))
    return events


FAIL_ANY_MESSAGE = """
CREATE TRIGGER fail_message_insert
BEFORE INSERT ON messages
BEGIN
    SELECT RAISE(ABORT, 'injected storage detail');
END
"""

FAIL_ASSISTANT_MESSAGE = """
CREATE TRIGGER fail_assistant_insert
BEFORE INSERT ON messages
WHEN NEW.role = 'assistant'
BEGIN
    SELECT RAISE(ABORT, 'injected storage detail');
END
"""


def test_stream_prepare_persistence_failure_is_classified(tmp_path):
    repository, application = make_app(tmp_path, FAIL_ANY_MESSAGE)
    client = TestClient(application, raise_server_exceptions=False)

    response = client.post("/agent/stream", json={"text": "hello"})

    assert response.status_code == 200
    events = sse_events(response.text)
    assert [event_type for event_type, _data in events] == [
        "error",
        "done",
    ]
    error = events[0][1]["error"]
    assert error["code"] == "PERSISTENCE_ERROR"
    assert error["message"] == "数据存储暂时不可用"
    assert error["request_id"]
    assert events[1][1]["ok"] is False
    assert events[1][1]["reason"] == "persistence_error"
    # Internal storage detail never reaches the client, and the
    # failed prepare persisted nothing.
    assert "injected storage detail" not in response.text
    assert "INTERNAL_ERROR" not in response.text
    assert repository.list_conversations() == []
    repository.close()


def test_non_stream_prepare_failure_still_503_same_code(tmp_path):
    repository, application = make_app(tmp_path, FAIL_ANY_MESSAGE)
    client = TestClient(application, raise_server_exceptions=False)

    response = client.post("/agent", json={"text": "hello"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PERSISTENCE_ERROR"
    assert response.json()["error"]["message"] == "数据存储暂时不可用"
    assert "injected storage detail" not in response.text
    repository.close()


def test_stream_completion_persistence_failure_is_classified(tmp_path):
    repository, application = make_app(tmp_path, FAIL_ASSISTANT_MESSAGE)
    client = TestClient(application, raise_server_exceptions=False)

    response = client.post("/agent/stream", json={"text": "hello"})

    assert response.status_code == 200
    events = sse_events(response.text)
    # Model events flow first; the failure lands when the done
    # event tries to persist the assistant message atomically.
    assert events[-2][0] == "error"
    assert events[-2][1]["error"]["code"] == "PERSISTENCE_ERROR"
    assert events[-1][0] == "done"
    assert events[-1][1]["ok"] is False
    assert events[-1][1]["reason"] == "persistence_error"
    assert "injected storage detail" not in response.text
    # Completion rolled back: no assistant message, and the task
    # is not marked completed with its answer lost.
    conversations = repository.list_conversations()
    assert len(conversations) == 1
    messages = repository.list_messages(conversations[0].id)
    assert [(m.role, m.content) for m in messages] == [("user", "hello")]
    tasks = repository.list_tasks(conversations[0].id)
    assert [task.status for task in tasks] == ["running"]
    repository.close()
