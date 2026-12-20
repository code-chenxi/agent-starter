import asyncio
from pathlib import Path

import pytest

from app.models.base import (
    Message,
    ModelClient,
    ModelResponse,
    ModelUsage,
    ModelTimeoutError,
    ToolSchema,
)
from app.models.mock import MockModelClient
from app.rag import (
    KnowledgeBaseEmptyError,
    KnowledgeUnavailableError,
    RagService,
)


class RecordingModel(ModelClient):
    mode = "real"

    def __init__(self, response=None, error=None):
        self.response = response or ModelResponse(
            content="Use pytest to verify the suite [S1].",
            usage=ModelUsage(prompt_tokens=30, completion_tokens=8),
        )
        self.error = error
        self.calls = []

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        self.calls.append((messages, tools))
        if self.error:
            raise self.error
        return self.response


def write_corpus(root: Path) -> None:
    (root / "testing.md").write_text(
        "# Testing\n\n## Offline checks\n\n"
        "Run pytest to verify the offline test suite. " + "detail " * 20,
        encoding="utf-8",
    )
    (root / "deploy.md").write_text(
        "# Deployment\n\nSQLite data is stored in a persistent volume.",
        encoding="utf-8",
    )


def test_retrieval_is_passed_to_model_with_numbered_sources(tmp_path):
    write_corpus(tmp_path)
    model = RecordingModel()
    service = RagService(tmp_path, model)

    result = asyncio.run(service.query("How do I verify the offline test suite?"))

    assert result.status == "answered"
    assert result.answer == "Use pytest to verify the suite [S1]."
    assert result.model_calls == 1
    assert result.usage.total_tokens == 38
    assert len(model.calls) == 1
    messages, tools = model.calls[0]
    assert tools == []
    assert "only the numbered sources" in messages[0].content
    assert "[S1]" in messages[1].content
    assert "testing.md" in messages[1].content
    assert result.citations[0].ref == "S1"
    assert result.citations[0].source == "testing.md"
    assert result.citations[0].heading == "Offline checks"


def test_invalid_only_citations_return_insufficient_evidence(tmp_path):
    write_corpus(tmp_path)
    model = RecordingModel(
        response=ModelResponse(
            content="Run pytest [S99].",
            usage=ModelUsage(prompt_tokens=10, completion_tokens=4),
        )
    )
    service = RagService(tmp_path, model)

    result = asyncio.run(service.query("offline pytest suite"))

    assert result.status == "insufficient_evidence"
    assert result.citations == []
    assert "[S99]" not in result.answer
    assert "[S1]" not in result.answer
    assert result.model_calls == 1
    assert result.usage.total_tokens == 14


def test_explicit_refusal_is_not_force_grounded(tmp_path):
    write_corpus(tmp_path)
    model = RecordingModel(
        response=ModelResponse(
            content=(
                "The sources do not contain the answer, "
                "so there is not enough evidence [S1]."
            ),
            usage=ModelUsage(prompt_tokens=10, completion_tokens=4),
        )
    )
    service = RagService(tmp_path, model)

    result = asyncio.run(service.query("offline pytest suite"))

    assert result.status == "insufficient_evidence"
    assert result.citations == []
    assert result.model_calls == 1


def test_citations_stay_within_sources_sent_to_model(tmp_path):
    for index in range(8):
        (tmp_path / f"doc{index}.md").write_text(
            f"# Doc {index}\n\npytest verification detail {index} "
            + "filler " * 300,
            encoding="utf-8",
        )
    model = RecordingModel(
        response=ModelResponse(
            content="Use pytest [S8].",
            usage=ModelUsage(prompt_tokens=10, completion_tokens=4),
        )
    )
    service = RagService(tmp_path, model)

    result = asyncio.run(
        service.query("pytest verification", top_k=8)
    )

    prompt = model.calls[0][0][1].content
    assert "[S8]" not in prompt
    assert result.retrieved_count == 8
    assert result.status == "insufficient_evidence"
    assert result.citations == []


def test_mock_mode_generates_deterministic_extractive_answer(tmp_path):
    write_corpus(tmp_path)
    service = RagService(tmp_path, MockModelClient())

    first = asyncio.run(service.query("offline pytest suite"))
    second = asyncio.run(service.query("offline pytest suite"))

    assert first == second
    assert first.status == "answered"
    assert first.model_calls == 0
    assert len(first.citations) == 1
    assert "[S1]" in first.answer
    assert first.citations[0].source == "testing.md"


def test_no_match_abstains_without_calling_model(tmp_path):
    write_corpus(tmp_path)
    model = RecordingModel()
    service = RagService(tmp_path, model)

    result = asyncio.run(service.query("quantum banana recipes"))

    assert result.status == "insufficient_evidence"
    assert result.citations == []
    assert result.retrieved_count == 0
    assert result.model_calls == 0
    assert model.calls == []


def test_missing_directory_is_empty_and_unreadable_corpus_is_unavailable(
    tmp_path,
):
    empty_service = RagService(tmp_path / "missing", MockModelClient())
    assert empty_service.status().status == "empty"
    with pytest.raises(KnowledgeBaseEmptyError):
        asyncio.run(empty_service.query("anything"))

    outside = tmp_path.parent / "rag-outside.md"
    outside.write_text("# Outside", encoding="utf-8")
    (tmp_path / "escape.md").symlink_to(outside)
    unsafe_service = RagService(tmp_path, MockModelClient())

    assert unsafe_service.status().status == "unavailable"
    with pytest.raises(KnowledgeUnavailableError):
        asyncio.run(unsafe_service.query("anything"))


def test_model_errors_propagate_for_api_mapping(tmp_path):
    write_corpus(tmp_path)
    service = RagService(tmp_path, RecordingModel(error=ModelTimeoutError("late")))

    with pytest.raises(ModelTimeoutError):
        asyncio.run(service.query("offline pytest suite"))


def test_status_reports_documents_and_chunks(tmp_path):
    write_corpus(tmp_path)
    status = RagService(tmp_path, MockModelClient()).status()

    assert status.status == "ready"
    assert status.documents == 2
    assert status.chunks >= 2
    assert status.retriever == "bm25"


def write_overlong_heading_corpus(root: Path) -> str:
    heading = "x" * 6000
    (root / "long.md").write_text(
        f"# {heading}\n\npytest verification detail for the offline suite.",
        encoding="utf-8",
    )
    return heading


def test_overlong_heading_does_not_starve_mock_query(tmp_path):
    heading = write_overlong_heading_corpus(tmp_path)
    service = RagService(tmp_path, MockModelClient())

    result = asyncio.run(service.query("pytest verification"))

    assert result.status == "answered"
    assert "[S1]" in result.answer
    assert len(result.citations) == 1
    # Citation metadata stays exact; only the prompt label is capped.
    assert result.citations[0].heading == heading


def test_overlong_heading_header_is_truncated_within_budget(tmp_path):
    write_overlong_heading_corpus(tmp_path)
    model = RecordingModel()
    service = RagService(tmp_path, model)

    result = asyncio.run(service.query("pytest verification"))

    assert result.status == "answered"
    prompt = model.calls[0][0][1].content
    assert "x" * 300 not in prompt
    context = prompt.split("\n\nQuestion:\n")[0].removeprefix("Sources:\n")
    assert len(context) <= 5000


def test_empty_context_selection_abstains_without_model_call(
    tmp_path,
    monkeypatch,
):
    write_corpus(tmp_path)
    monkeypatch.setattr(
        RagService,
        "_select_context",
        staticmethod(lambda hits: ([], "")),
    )
    mock_result = asyncio.run(
        RagService(tmp_path, MockModelClient()).query("offline pytest suite")
    )
    model = RecordingModel()
    real_result = asyncio.run(
        RagService(tmp_path, model).query("offline pytest suite")
    )

    for result in (mock_result, real_result):
        assert result.status == "insufficient_evidence"
        assert result.citations == []
        assert result.retrieved_count >= 1
        assert result.model_calls == 0
    assert model.calls == []
