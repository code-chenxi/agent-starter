"""Corrupt stored JSON rows fail closed as PersistenceError.

Stored steps/usage/arguments are written by this process, so a row
that no longer parses under the writer's rules is corruption.  Reads
must classify it (the API maps PersistenceError to
503 PERSISTENCE_ERROR) instead of leaking bare JSONDecodeError /
ValueError / RecursionError / ValidationError, silently accepting
non-finite numbers, or degrading to empty history/arguments.
"""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.models.mock import MockModelClient
from app.persistence import PersistenceError, SQLiteRepository

SECRET = "stored-secret-marker"


def make_task(tmp_path):
    database = tmp_path / "agent.db"
    repository = SQLiteRepository(database)
    conversation = repository.create_conversation("corruption")
    task = repository.create_task(conversation.id, "hello", "request-1")
    return database, repository, conversation, task


def corrupt(database, statement, parameters):
    connection = sqlite3.connect(database)
    connection.execute(statement, parameters)
    connection.commit()
    connection.close()


@pytest.mark.parametrize(
    "column,value",
    [
        ("steps_json", "{not json"),
        ("steps_json", '[{"x": ' + '{"x": ' * 200 + "1" + "}" * 200 + "}]"),
        ("steps_json", '[{"x": NaN}]'),
        ("steps_json", '[{"x": 1e999}]'),
        ("steps_json", '{"tool": "calculator"}'),
        ("steps_json", "[1, 2]"),
        ("usage_json", '{"total_tokens": ' + "9" * 5000 + "}"),
        ("usage_json", '{"total_tokens": true}'),
        ("usage_json", '{"total_tokens": 1.5}'),
        ("usage_json", "[1]"),
    ],
)
def test_corrupt_task_json_is_classified(tmp_path, column, value):
    database, repository, _conversation, task = make_task(tmp_path)
    corrupt(
        database,
        f"UPDATE agent_tasks SET {column} = ? WHERE id = ?",
        (value, task.id),
    )

    with pytest.raises(PersistenceError) as raised:
        repository.get_task(task.id)

    assert column in str(raised.value)
    assert raised.value.__cause__ is None
    repository.close()


def test_corrupt_row_content_is_never_echoed(tmp_path):
    database, repository, _conversation, task = make_task(tmp_path)
    corrupt(
        database,
        "UPDATE agent_tasks SET steps_json = ? WHERE id = ?",
        (f'[{{"token": "{SECRET}",}}]', task.id),
    )

    with pytest.raises(PersistenceError) as raised:
        repository.get_task(task.id)

    assert SECRET not in str(raised.value)
    repository.close()


def test_one_corrupt_row_fails_the_task_list_closed(tmp_path):
    database, repository, conversation, task = make_task(tmp_path)
    repository.create_task(conversation.id, "second", "request-2")
    corrupt(
        database,
        "UPDATE agent_tasks SET usage_json = '{bad' WHERE id = ?",
        (task.id,),
    )

    # Explicit policy: history is not silently truncated around the
    # corrupt row; the whole read fails with the classified error.
    with pytest.raises(PersistenceError, match="usage_json"):
        repository.list_tasks(conversation.id)
    repository.close()


def test_empty_stored_json_keeps_historical_defaults(tmp_path):
    database, repository, _conversation, task = make_task(tmp_path)
    corrupt(
        database,
        "UPDATE agent_tasks SET steps_json = '', usage_json = '' "
        "WHERE id = ?",
        (task.id,),
    )

    restored = repository.get_task(task.id)

    assert restored is not None
    assert restored.steps == []
    assert restored.usage == {}
    repository.close()


def make_approval(tmp_path):
    database, repository, conversation, task = make_task(tmp_path)
    repository.mark_task_running(task.id)
    approval = repository.create_approval_for_task(
        task.id,
        conversation.id,
        tool_call_id="call-1",
        tool_name="delete_record",
        arguments={"record_id": "record-1"},
        steps=[],
        usage={},
        model_calls=1,
    )
    return database, repository, conversation, task, approval


@pytest.mark.parametrize(
    "value",
    [
        "{not json",
        '["record-1"]',
        '{"record_id": NaN}',
        '{"x": ' + '{"x": ' * 200 + "1" + "}" * 200 + "}",
    ],
)
def test_corrupt_approval_arguments_are_classified(tmp_path, value):
    database, repository, _conversation, _task, approval = make_approval(
        tmp_path
    )
    corrupt(
        database,
        "UPDATE tool_approvals SET arguments_json = ? WHERE id = ?",
        (value, approval.id),
    )

    # Never degrade to {}: that could execute the tool with arguments
    # nobody approved.
    with pytest.raises(PersistenceError, match="arguments_json"):
        repository.get_approval(approval.id)
    repository.close()


def test_finalize_rolls_back_on_corrupt_steps_and_retries(tmp_path):
    database, repository, conversation, task, approval = make_approval(
        tmp_path
    )
    corrupt(
        database,
        "UPDATE tool_approvals SET status = 'approved', result = 'done' "
        "WHERE id = ?",
        (approval.id,),
    )
    corrupt(
        database,
        "UPDATE agent_tasks SET steps_json = ? WHERE id = ?",
        ('{"tool": "delete_record"}', task.id),
    )

    with pytest.raises(PersistenceError, match="steps_json"):
        repository.finalize_approval_task(approval.id)

    # The transaction rolled back: no assistant message was inserted
    # and the task is still awaiting approval, so repairing the row
    # lets the same finalize reconcile without re-executing anything.
    connection = sqlite3.connect(database)
    status = connection.execute(
        "SELECT status FROM agent_tasks WHERE id = ?", (task.id,)
    ).fetchone()[0]
    messages = connection.execute(
        "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
        (conversation.id,),
    ).fetchone()[0]
    connection.close()
    assert status == "awaiting_approval"
    assert messages == 0

    corrupt(
        database,
        "UPDATE agent_tasks SET steps_json = '[]' WHERE id = ?",
        (task.id,),
    )
    _approval, finalized_task, changed = repository.finalize_approval_task(
        approval.id
    )
    assert changed is True
    assert finalized_task is not None
    assert finalized_task.status == "completed"
    assert finalized_task.steps[0]["tool"] == "delete_record"
    repository.close()


def test_corrupt_task_row_is_503_at_the_api(tmp_path):
    database = tmp_path / "agent.db"
    app = create_app(
        Settings(model_mode="mock", database_path=str(database)),
        model_client=MockModelClient(),
    )
    with TestClient(app) as client:
        created = client.post("/agent", json={"text": "calc 6*7"})
        assert created.status_code == 200
        task_id = created.json()["task_id"]
        corrupt(
            database,
            "UPDATE agent_tasks SET steps_json = '{bad' WHERE id = ?",
            (task_id,),
        )

        response = client.get(f"/tasks/{task_id}")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PERSISTENCE_ERROR"
