"""Conversation rename and title search.

``PATCH /conversations/{id}`` renames with the same 200-character
bound as creation but rejects blank titles instead of defaulting,
returns the uniform 404 envelope for a missing conversation, and
bumps ``updated_at``.  ``GET /conversations?q=...`` is a literal
title-substring filter: the term is a bound parameter with LIKE
wildcards escaped, so ``%``/``_``/backslash and injection-shaped
input match only titles containing that exact text, and pagination
behaves exactly as the unfiltered listing.
"""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.persistence import SQLiteRepository


def make_app(tmp_path, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        )
    )


def create(client, title):
    response = client.post("/conversations", json={"title": title})
    assert response.status_code == 201
    return response.json()


def set_updated_at(tmp_path, conversation_id, updated_at):
    connection = sqlite3.connect(tmp_path / "agent.db")
    try:
        with connection:
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (updated_at, conversation_id),
            )
    finally:
        connection.close()


def test_rename_round_trip_strips_and_bumps_updated_at(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        first = create(client, "Old title")
        second = create(client, "Other chat")
        # Pin the renamed conversation to the back of the listing
        # so the updated_at bump is observable, not timing luck.
        set_updated_at(
            tmp_path, first["id"], "2020-01-01T00:00:00+00:00"
        )
        set_updated_at(
            tmp_path, second["id"], "2020-01-02T00:00:00+00:00"
        )
        assert [
            item["id"] for item in client.get("/conversations").json()
        ] == [second["id"], first["id"]]

        response = client.patch(
            f"/conversations/{first['id']}",
            json={"title": "  New title  "},
        )

        assert response.status_code == 200
        renamed = response.json()
        assert renamed["id"] == first["id"]
        assert renamed["title"] == "New title"
        assert renamed["created_at"] == first["created_at"]
        assert renamed["updated_at"] > "2020-01-02T00:00:00+00:00"

        detail = client.get(f"/conversations/{first['id']}").json()
        assert detail["conversation"]["title"] == "New title"
        assert [
            item["id"] for item in client.get("/conversations").json()
        ] == [first["id"], second["id"]]
        # Search sees the new title, not the old one.
        assert [
            item["id"]
            for item in client.get(
                "/conversations", params={"q": "New title"}
            ).json()
        ] == [first["id"]]
        assert (
            client.get(
                "/conversations", params={"q": "Old title"}
            ).json()
            == []
        )


def test_rename_accepts_exactly_200_characters(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        conversation = create(client, "x")
        title = "y" * 200

        response = client.patch(
            f"/conversations/{conversation['id']}",
            json={"title": title},
        )

    assert response.status_code == 200
    assert response.json()["title"] == title


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": ""},
        {"title": "   "},
        {"title": None},
        {"title": 123},
        {"title": "x" * 201},
    ],
)
def test_rename_rejects_invalid_titles_and_keeps_stored_title(
    tmp_path, payload
):
    with TestClient(make_app(tmp_path)) as client:
        conversation = create(client, "Keep me")

        response = client.patch(
            f"/conversations/{conversation['id']}", json=payload
        )
        detail = client.get(f"/conversations/{conversation['id']}")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert detail.json()["conversation"]["title"] == "Keep me"
    assert (
        detail.json()["conversation"]["updated_at"]
        == conversation["updated_at"]
    )


def test_rename_without_body_is_422(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        conversation = create(client, "Keep me")
        response = client.patch(f"/conversations/{conversation['id']}")

    assert response.status_code == 422


def test_rename_missing_conversation_uses_uniform_404(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.patch(
            "/conversations/missing",
            headers={"X-Request-ID": "rename-missing-1"},
            json={"title": "New title"},
        )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "CONVERSATION_NOT_FOUND",
            "message": "会话不存在",
            "request_id": "rename-missing-1",
        }
    }


def test_search_matches_substring_case_insensitively_for_ascii(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        alpha = create(client, "Alpha project")
        notes = create(client, "alpha notes")
        create(client, "Beta plan")
        chinese = create(client, "中文标题甲")
        create(client, "中文标题乙")

        upper = client.get("/conversations", params={"q": "ALPHA"})
        stripped = client.get(
            "/conversations", params={"q": "  alpha  "}
        )
        substring = client.get(
            "/conversations", params={"q": "标题甲"}
        )
        no_match = client.get(
            "/conversations", params={"q": "gamma"}
        )

    assert {item["id"] for item in upper.json()} == {
        alpha["id"],
        notes["id"],
    }
    assert {item["id"] for item in stripped.json()} == {
        alpha["id"],
        notes["id"],
    }
    assert [item["id"] for item in substring.json()] == [chinese["id"]]
    assert no_match.json() == []


def test_search_treats_wildcards_and_injection_literally(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        percent = create(client, "Beta 100% done")
        create(client, "Beta 1000 done")
        underscore = create(client, "under_score")
        create(client, "underXscore")
        backslash = create(client, "back\\slash")
        injection = create(client, "' OR 1=1 --")

        def search(term):
            response = client.get(
                "/conversations", params={"q": term}
            )
            assert response.status_code == 200
            return [item["id"] for item in response.json()]

        assert search("100%") == [percent["id"]]
        assert search("%") == [percent["id"]]
        assert search("under_score") == [underscore["id"]]
        assert search("_") == [underscore["id"]]
        assert search("back\\slash") == [backslash["id"]]
        assert search("\\") == [backslash["id"]]
        assert search("' OR 1=1 --") == [injection["id"]]
        assert search("' OR '1'='1") == []
        assert search('"; DROP TABLE conversations; --') == []
        # The table and every row survived the injection attempts.
        assert len(client.get("/conversations").json()) == 6


def test_search_blank_query_lists_everything(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        create(client, "One")
        create(client, "Two")

        for params in ({}, {"q": ""}, {"q": "   "}):
            response = client.get("/conversations", params=params)
            assert response.status_code == 200
            assert len(response.json()) == 2


def test_search_pagination_matches_unfiltered_ordering(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        matching = []
        for index in range(5):
            matching.append(create(client, f"match {index}"))
            if index < 2:
                create(client, f"other {index}")
        # Deterministic updated_at: later index sorts first.
        for index, conversation in enumerate(matching):
            set_updated_at(
                tmp_path,
                conversation["id"],
                f"2026-01-01T00:00:0{index}+00:00",
            )
        expected = [item["id"] for item in reversed(matching)]

        pages = []
        for offset in (0, 2, 4):
            response = client.get(
                "/conversations",
                params={"q": "match", "limit": 2, "offset": offset},
            )
            assert response.status_code == 200
            pages.extend(item["id"] for item in response.json())
        beyond = client.get(
            "/conversations",
            params={"q": "match", "limit": 2, "offset": 5},
        )

    assert pages == expected
    assert beyond.json() == []


def test_search_query_length_is_capped(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        create(client, "One")

        at_cap = client.get(
            "/conversations", params={"q": "x" * 200}
        )
        over_cap = client.get(
            "/conversations", params={"q": "x" * 201}
        )

    assert at_cap.status_code == 200
    assert at_cap.json() == []
    assert over_cap.status_code == 422
    assert over_cap.json()["error"]["code"] == "VALIDATION_ERROR"


def test_rename_and_search_require_auth_when_token_configured(tmp_path):
    application = make_app(tmp_path, api_token="test-token-123")
    repository = application.state.repository
    conversation = repository.create_conversation("Secret chat")
    auth = {"Authorization": "Bearer test-token-123"}

    with TestClient(application) as client:
        assert (
            client.patch(
                f"/conversations/{conversation.id}",
                json={"title": "Renamed"},
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/conversations", params={"q": "Secret"}
            ).status_code
            == 401
        )
        renamed = client.patch(
            f"/conversations/{conversation.id}",
            headers=auth,
            json={"title": "Renamed"},
        )
        found = client.get(
            "/conversations", headers=auth, params={"q": "Renamed"}
        )

    assert renamed.status_code == 200
    assert [item["id"] for item in found.json()] == [conversation.id]
    # The unauthenticated rename never landed.
    assert repository.get_conversation(conversation.id).title == "Renamed"


def test_repository_rename_and_search_contract(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "agent.db"))
    conversation = repository.create_conversation("100% literal")
    repository.create_conversation("1000 literal")

    renamed = repository.rename_conversation(
        conversation.id, "  Still 100%  "
    )
    assert renamed is not None
    assert renamed.title == "Still 100%"
    assert repository.rename_conversation("missing", "Title") is None
    with pytest.raises(ValueError):
        repository.rename_conversation(conversation.id, "   ")
    with pytest.raises(ValueError):
        repository.rename_conversation(conversation.id, "x" * 201)
    # Failed renames wrote nothing.
    stored = repository.get_conversation(conversation.id)
    assert stored is not None
    assert stored.title == "Still 100%"
    assert stored.updated_at == renamed.updated_at

    assert [
        item.id for item in repository.list_conversations(query="100%")
    ] == [conversation.id]
    assert len(repository.list_conversations(query="  ")) == 2
    assert len(repository.list_conversations()) == 2
    repository.close()
