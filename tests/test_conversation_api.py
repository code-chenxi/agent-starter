from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def make_app(tmp_path):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
        )
    )


def test_create_list_and_get_empty_conversation(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        created = client.post(
            "/conversations",
            headers={"X-Request-ID": "create-conversation-1"},
            json={"title": "Persistent chat"},
        )

        assert created.status_code == 201
        conversation = created.json()
        assert conversation["title"] == "Persistent chat"

        listing = client.get("/conversations")
        detail = client.get(f"/conversations/{conversation['id']}")

        assert listing.status_code == 200
        assert listing.json()[0]["id"] == conversation["id"]
        assert detail.status_code == 200
        assert detail.json()["conversation"]["id"] == conversation["id"]
        assert detail.json()["messages"] == []
        assert detail.json()["tasks"] == []


def test_missing_conversation_uses_uniform_404_envelope(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get(
            "/conversations/missing",
            headers={"X-Request-ID": "missing-conversation-1"},
        )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "CONVERSATION_NOT_FOUND",
            "message": "会话不存在",
            "request_id": "missing-conversation-1",
        }
    }


def test_conversation_title_defaults_when_blank(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.post("/conversations", json={"title": "   "})

    assert response.status_code == 201
    assert response.json()["title"] == "新会话"
