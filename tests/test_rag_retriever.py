import pytest

from app.rag import (
    BM25Retriever,
    KnowledgeChunk,
    make_snippet,
    tokenize,
)


def chunk(
    identifier: str,
    content: str,
    *,
    source: str = "guide.md",
    heading: str | None = None,
    start: int = 0,
) -> KnowledgeChunk:
    return KnowledgeChunk(
        id=identifier,
        source=source,
        title="Guide",
        heading=heading,
        content=content,
        start_offset=start,
        end_offset=start + len(content),
    )


def test_tokenize_supports_english_chinese_and_mixed_text():
    assert tokenize("FastAPI runs locally") == ["fastapi", "runs", "locally"]
    assert tokenize("What is the local API?") == ["local", "api"]
    assert tokenize("本地知识库检索") == ["本地", "地知", "知识", "识库", "库检", "检索"]
    assert tokenize("部署 API 2026") == ["部署", "api", "2026"]
    assert tokenize("！？。") == []


def test_bm25_ranks_specific_document_first():
    retriever = BM25Retriever(
        [
            chunk("generic", "The project includes documentation and tests."),
            chunk(
                "docker",
                "Docker Compose starts the application and persists the SQLite volume.",
                heading="Deployment",
                start=100,
            ),
            chunk("testing", "Run pytest to verify the offline test suite."),
        ]
    )

    hits = retriever.search("Docker SQLite volume", top_k=2)

    assert hits[0].chunk_id == "docker"
    assert hits[0].source == "guide.md"
    assert hits[0].heading == "Deployment"
    assert hits[0].start_offset == 100
    assert hits[0].score > 0
    assert "Docker Compose" in hits[0].snippet


def test_chinese_query_retrieves_relevant_chunk():
    retriever = BM25Retriever(
        [
            chunk("approval", "高风险工具执行前需要人工审批，模型不能自行批准。"),
            chunk("storage", "会话与任务记录保存在 SQLite 数据库中。"),
        ]
    )

    hits = retriever.search("人工审批高风险工具", top_k=1)

    assert hits[0].chunk_id == "approval"
    assert hits[0].score >= 0.1


def test_retrieval_is_deterministic_for_equal_scores():
    retriever = BM25Retriever(
        [
            chunk("z-doc", "shared retrieval term"),
            chunk("a-doc", "shared retrieval term"),
        ]
    )

    first = retriever.search("shared")
    second = retriever.search("shared")

    assert [hit.chunk_id for hit in first] == ["a-doc", "z-doc"]
    assert [hit.model_dump() for hit in first] == [
        hit.model_dump() for hit in second
    ]


def test_empty_corpus_empty_query_and_threshold_abstain():
    assert BM25Retriever([]).search("anything") == []
    retriever = BM25Retriever([chunk("one", "known content")])
    assert retriever.search("   ") == []
    assert retriever.search("unrelated vocabulary") == []
    assert retriever.search("known", min_score=1000) == []


def test_duplicate_chunk_ids_are_rejected():
    with pytest.raises(ValueError, match="unique"):
        BM25Retriever(
            [
                chunk("same", "first"),
                chunk("same", "second"),
            ]
        )


def test_snippet_is_bounded_and_collapses_whitespace():
    content = "first line\n\n" + "word " * 100

    snippet = make_snippet(content, max_chars=40)

    assert len(snippet) <= 41
    assert "\n" not in snippet
    assert snippet.endswith("…")


@pytest.mark.parametrize(
    "kwargs",
    [{"k1": -0.1}, {"b": 1.1}, {"min_score": -1}],
)
def test_invalid_bm25_configuration_is_rejected(kwargs):
    with pytest.raises(ValueError):
        BM25Retriever([], **kwargs)
