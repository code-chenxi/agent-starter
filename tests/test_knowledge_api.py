from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.rag import MAX_KNOWLEDGE_DOCUMENT_BYTES
from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelTimeoutError,
    ModelUsage,
    ToolSchema,
)


class ApiModel(ModelClient):
    mode = "real"

    def __init__(self, *, error=None):
        self.error = error
        self.calls = []

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.calls.append(messages)
        if self.error:
            raise self.error
        return ModelResponse(
            content="Use pytest to verify the offline suite [S1].",
            usage=ModelUsage(prompt_tokens=20, completion_tokens=9),
        )


def make_client(tmp_path, model=None):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "testing.md").write_text(
        "# Testing\n\nRun pytest to verify the offline test suite.",
        encoding="utf-8",
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            knowledge_dir=str(knowledge),
        ),
        model_client=model or ApiModel(),
    )
    return TestClient(application)


def test_knowledge_status_and_grounded_query(tmp_path):
    model = ApiModel()
    client = make_client(tmp_path, model)

    status = client.get("/knowledge/status")
    response = client.post(
        "/knowledge/query",
        json={"question": "How do I verify the offline suite?", "top_k": 2},
    )

    assert status.status_code == 200
    assert status.json()["status"] == "ready"
    assert status.json()["documents"] == 1
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "answered"
    assert body["citations"][0]["source"] == "testing.md"
    assert body["citations"][0]["ref"] == "S1"
    assert body["model_calls"] == 1
    assert len(model.calls) == 1


def test_knowledge_query_abstains_without_evidence(tmp_path):
    client = make_client(tmp_path)

    response = client.post(
        "/knowledge/query",
        json={"question": "unrelated planetary geology"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []


def test_empty_knowledge_base_returns_stable_conflict(tmp_path):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            knowledge_dir=str(tmp_path / "missing"),
        ),
        model_client=ApiModel(),
    )
    client = TestClient(application)

    status = client.get("/knowledge/status")
    response = client.post("/knowledge/query", json={"question": "anything"})

    assert status.status_code == 200
    assert status.json()["status"] == "empty"
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "KNOWLEDGE_BASE_EMPTY"
    assert error["request_id"] == response.headers["X-Request-ID"]


def test_unsafe_knowledge_source_returns_unavailable(tmp_path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside", encoding="utf-8")
    (knowledge / "escape.md").symlink_to(outside)
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            knowledge_dir=str(knowledge),
        ),
        model_client=ApiModel(),
    )
    client = TestClient(application)

    status = client.get("/knowledge/status")
    response = client.post("/knowledge/query", json={"question": "anything"})

    assert status.json()["status"] == "unavailable"
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "KNOWLEDGE_UNAVAILABLE"


def test_model_failure_and_invalid_query_use_uniform_errors(tmp_path):
    client = make_client(tmp_path, ApiModel(error=ModelTimeoutError("late")))

    failed = client.post(
        "/knowledge/query",
        json={"question": "How do I verify the offline suite?"},
    )
    invalid = client.post("/knowledge/query", json={"question": "  "})

    assert failed.status_code == 504
    assert failed.json()["error"]["code"] == "MODEL_TIMEOUT"
    assert failed.json()["error"]["request_id"] == failed.headers["X-Request-ID"]
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"


def test_oversized_knowledge_document_returns_unavailable(tmp_path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "big.md").write_text(
        "# Big\n\n" + "x" * MAX_KNOWLEDGE_DOCUMENT_BYTES,
        encoding="utf-8",
    )
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=":memory:",
            knowledge_dir=str(knowledge),
        ),
        model_client=ApiModel(),
    )
    client = TestClient(application)

    status = client.get("/knowledge/status")
    response = client.post(
        "/knowledge/query",
        json={"question": "anything"},
    )

    assert status.json()["status"] == "unavailable"
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "KNOWLEDGE_UNAVAILABLE"
