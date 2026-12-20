from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.persistence import MAX_PAGINATION_OFFSET, SQLiteRepository


def _seeded_client(message_count: int, task_count: int):
    repository = SQLiteRepository(":memory:")
    conversation = repository.create_conversation("big")
    for index in range(message_count):
        repository.add_message(conversation.id, "user", f"m{index}")
    for index in range(task_count):
        repository.create_task(
            conversation.id, f"t{index}", f"request-{index}"
        )
    application = create_app(
        Settings(model_mode="mock", database_path=":memory:"),
        repository=repository,
    )
    return TestClient(application), repository, conversation.id


def test_repository_messages_and_tasks_are_bounded_and_pageable():
    repository = SQLiteRepository(":memory:")
    conversation = repository.create_conversation("big")
    for index in range(505):
        repository.add_message(conversation.id, "user", f"m{index}")
        repository.create_task(
            conversation.id, f"t{index}", f"request-{index}"
        )

    assert len(repository.list_messages(conversation.id)) == 500
    assert len(repository.list_tasks(conversation.id)) == 500
    assert repository.count_messages(conversation.id) == 505
    assert repository.count_tasks(conversation.id) == 505

    rest_messages = repository.list_messages(
        conversation.id, limit=500, offset=500
    )
    rest_tasks = repository.list_tasks(
        conversation.id, limit=500, offset=500
    )
    assert [m.content for m in rest_messages] == [
        f"m{index}" for index in range(500, 505)
    ]
    assert [t.input_text for t in rest_tasks] == [
        f"t{index}" for index in range(500, 505)
    ]

    # Limits are clamped to the same 1..2000 range as list_messages.
    assert len(repository.list_tasks(conversation.id, limit=10**9)) == 505
    assert len(repository.list_messages(conversation.id, limit=0)) == 1
    assert len(repository.list_tasks(conversation.id, limit=0)) == 1
    repository.close()


def test_conversation_detail_marks_truncation_and_pages():
    client, repository, conversation_id = _seeded_client(505, 503)

    detail = client.get(f"/conversations/{conversation_id}").json()
    assert len(detail["messages"]) == 500
    assert detail["messages_total"] == 505
    assert detail["messages_truncated"] is True
    assert len(detail["tasks"]) == 500
    assert detail["tasks_total"] == 503
    assert detail["tasks_truncated"] is True

    rest = client.get(
        f"/conversations/{conversation_id}",
        params={"messages_offset": 500, "tasks_offset": 500},
    ).json()
    assert [m["content"] for m in rest["messages"]] == [
        f"m{index}" for index in range(500, 505)
    ]
    assert rest["messages_truncated"] is False
    assert [t["input_text"] for t in rest["tasks"]] == [
        f"t{index}" for index in range(500, 503)
    ]
    assert rest["tasks_truncated"] is False

    page = client.get(
        f"/conversations/{conversation_id}",
        params={
            "messages_limit": 2,
            "messages_offset": 1,
            "tasks_limit": 1,
        },
    ).json()
    assert [m["content"] for m in page["messages"]] == ["m1", "m2"]
    assert page["messages_truncated"] is True
    assert [t["input_text"] for t in page["tasks"]] == ["t0"]
    assert page["tasks_truncated"] is True
    repository.close()


def test_conversation_detail_small_history_not_truncated():
    client, repository, conversation_id = _seeded_client(2, 1)

    detail = client.get(f"/conversations/{conversation_id}").json()

    assert len(detail["messages"]) == 2
    assert detail["messages_total"] == 2
    assert detail["messages_truncated"] is False
    assert len(detail["tasks"]) == 1
    assert detail["tasks_total"] == 1
    assert detail["tasks_truncated"] is False
    repository.close()


def test_conversation_detail_exact_page_boundary_not_truncated():
    client, repository, conversation_id = _seeded_client(3, 3)

    detail = client.get(
        f"/conversations/{conversation_id}",
        params={"messages_limit": 3, "tasks_limit": 3},
    ).json()

    assert detail["messages_truncated"] is False
    assert detail["tasks_truncated"] is False
    repository.close()


def test_conversation_detail_rejects_invalid_pagination():
    client, repository, conversation_id = _seeded_client(1, 1)

    for params in (
        {"messages_limit": 0},
        {"messages_limit": 2001},
        {"messages_offset": -1},
        {"tasks_limit": 0},
        {"tasks_limit": 2001},
        {"tasks_offset": -1},
    ):
        response = client.get(
            f"/conversations/{conversation_id}", params=params
        )
        assert response.status_code == 422, params
    repository.close()


def test_pagination_offsets_above_cap_return_422_not_500():
    client, repository, conversation_id = _seeded_client(1, 1)

    for huge in (MAX_PAGINATION_OFFSET + 1, 2**63, 10**30):
        response = client.get("/conversations", params={"offset": huge})
        assert response.status_code == 422, huge
        for param in ("messages_offset", "tasks_offset"):
            response = client.get(
                f"/conversations/{conversation_id}", params={param: huge}
            )
            assert response.status_code == 422, (param, huge)
    repository.close()


def test_pagination_offset_at_cap_is_accepted():
    client, repository, conversation_id = _seeded_client(1, 1)

    response = client.get(
        "/conversations", params={"offset": MAX_PAGINATION_OFFSET}
    )
    assert response.status_code == 200
    assert response.json() == []

    detail = client.get(
        f"/conversations/{conversation_id}",
        params={
            "messages_offset": MAX_PAGINATION_OFFSET,
            "tasks_offset": MAX_PAGINATION_OFFSET,
        },
    )
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["messages"] == []
    assert payload["messages_truncated"] is False
    assert payload["tasks"] == []
    assert payload["tasks_truncated"] is False
    repository.close()


def test_repository_huge_offset_clamps_instead_of_overflowing():
    repository = SQLiteRepository(":memory:")
    conversation = repository.create_conversation("big")
    repository.add_message(conversation.id, "user", "m0")
    repository.create_task(conversation.id, "t0", "request-0")

    huge = 10**30
    assert repository.list_conversations(offset=huge) == []
    assert repository.list_messages(conversation.id, offset=huge) == []
    assert repository.list_tasks(conversation.id, offset=huge) == []
    repository.close()
