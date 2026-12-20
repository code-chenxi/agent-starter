import pytest

from app.rag import (
    MAX_KNOWLEDGE_DOCUMENTS,
    MAX_KNOWLEDGE_DOCUMENT_BYTES,
    KnowledgeSourceError,
    chunk_document,
    index_markdown_directory,
    load_markdown_documents,
)
from app.rag.models import MarkdownDocument


def test_loads_supported_markdown_recursively_in_stable_order(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "b.md").write_text("# Beta\n\nSecond document.", encoding="utf-8")
    (tmp_path / "nested" / "a.md").write_text(
        "# Alpha\n\nFirst document.",
        encoding="utf-8",
    )
    (tmp_path / "ignored.txt").write_text("not Markdown", encoding="utf-8")
    (tmp_path / ".hidden.md").write_text("# Hidden", encoding="utf-8")
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache" / "hidden.md").write_text("# Hidden", encoding="utf-8")

    documents = load_markdown_documents(tmp_path)

    assert [document.source for document in documents] == ["b.md", "nested/a.md"]
    assert [document.title for document in documents] == ["Beta", "Alpha"]


def test_chunker_preserves_heading_offsets_and_stable_ids():
    content = (
        "# Guide\n\n"
        "Introduction text.\n\n"
        "## Installation\n\n"
        "Run the installer.\n\n"
        "## Chinese\n\n"
        "本地知识库支持中文检索。\n"
    )
    document = MarkdownDocument(
        source="docs/guide.md",
        title="Guide",
        content=content,
    )

    first = chunk_document(document)
    second = chunk_document(document)

    assert first == second
    assert [chunk.heading for chunk in first] == ["Guide", "Installation", "Chinese"]
    assert [chunk.id for chunk in first] == [chunk.id for chunk in second]
    assert len({chunk.id for chunk in first}) == len(first)
    for chunk in first:
        assert content[chunk.start_offset : chunk.end_offset] == chunk.content
        assert chunk.source == "docs/guide.md"
        assert chunk.title == "Guide"


def test_long_sections_chunk_with_overlap_and_bounded_size():
    paragraphs = [
        f"Paragraph {index} contains enough words to make a predictable chunk."
        for index in range(20)
    ]
    document = MarkdownDocument(
        source="long.md",
        title="Long",
        content="# Long\n\n" + "\n\n".join(paragraphs),
    )

    chunks = chunk_document(document, chunk_size=180, overlap=30)

    assert len(chunks) > 1
    assert all(len(chunk.content) <= 180 for chunk in chunks)
    assert all(chunk.heading == "Long" for chunk in chunks)
    for previous, current in zip(chunks, chunks[1:]):
        assert current.start_offset < previous.end_offset


def test_headings_inside_fenced_code_do_not_create_sections():
    content = (
        "# Commands\n\n"
        "```bash\n"
        "# This is a shell comment\n"
        "echo hello\n"
        "```\n\n"
        "After the code block."
    )
    document = MarkdownDocument(
        source="commands.md",
        title="Commands",
        content=content,
    )

    chunks = chunk_document(document)

    assert len(chunks) == 1
    assert all(chunk.heading == "Commands" for chunk in chunks)
    assert "# This is a shell comment" in chunks[0].content


def test_loader_skips_blank_files_and_rejects_symlink_escape(tmp_path):
    (tmp_path / "blank.md").write_text(" \n", encoding="utf-8")
    assert load_markdown_documents(tmp_path) == []

    outside = tmp_path.parent / "outside-secret.md"
    outside.write_text("# Outside", encoding="utf-8")
    link = tmp_path / "escape.md"
    link.symlink_to(outside)

    with pytest.raises(KnowledgeSourceError, match="escapes"):
        load_markdown_documents(tmp_path)


def test_loader_rejects_missing_root_and_invalid_utf8(tmp_path):
    with pytest.raises(KnowledgeSourceError, match="existing directory"):
        load_markdown_documents(tmp_path / "missing")

    invalid = tmp_path / "invalid.md"
    invalid.write_bytes(b"\xff\xfe")
    with pytest.raises(KnowledgeSourceError, match="invalid.md"):
        load_markdown_documents(tmp_path)


def test_index_maps_metadata_to_parent_document(tmp_path):
    path = tmp_path / "faq.md"
    path.write_text(
        "# FAQ\n\nQuestion one.\n\n## Billing\n\nBilling answer.",
        encoding="utf-8",
    )

    chunks = index_markdown_directory(tmp_path, chunk_size=80, overlap=0)

    assert [chunk.heading for chunk in chunks] == ["FAQ", "Billing"]
    assert all(chunk.source == "faq.md" for chunk in chunks)
    assert all(chunk.title == "FAQ" for chunk in chunks)


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [(49, 0), (50, 50), (50, -1)],
)
def test_invalid_chunk_parameters_are_rejected(chunk_size, overlap):
    document = MarkdownDocument(source="a.md", title="A", content="# A\n\nBody")
    with pytest.raises(ValueError):
        chunk_document(document, chunk_size=chunk_size, overlap=overlap)


def test_loader_rejects_oversized_document_without_echoing_content(tmp_path):
    secret = "oversized-secret-marker"
    (tmp_path / "big.md").write_text(
        "# Big\n\n" + secret + "x" * MAX_KNOWLEDGE_DOCUMENT_BYTES,
        encoding="utf-8",
    )

    with pytest.raises(KnowledgeSourceError) as raised:
        load_markdown_documents(tmp_path)

    message = str(raised.value)
    assert "big.md" in message
    assert str(MAX_KNOWLEDGE_DOCUMENT_BYTES) in message
    assert secret not in message


def test_loader_accepts_document_exactly_at_size_limit(tmp_path):
    header = "# Exact\n\n"
    content = header + "x" * (MAX_KNOWLEDGE_DOCUMENT_BYTES - len(header))
    (tmp_path / "exact.md").write_text(content, encoding="utf-8")

    documents = load_markdown_documents(tmp_path)

    assert len(documents) == 1
    assert documents[0].content == content


def test_loader_rejects_corpus_over_document_count_limit(tmp_path):
    for index in range(MAX_KNOWLEDGE_DOCUMENTS):
        (tmp_path / f"doc-{index:04d}.md").write_text(
            f"# Doc {index}\n\nBody {index}.",
            encoding="utf-8",
        )
    # Hidden files are skipped and do not count toward the cap.
    (tmp_path / ".hidden.md").write_text("# Hidden", encoding="utf-8")
    assert len(load_markdown_documents(tmp_path)) == MAX_KNOWLEDGE_DOCUMENTS

    (tmp_path / "one-too-many.md").write_text(
        "# Extra\n\nBody.",
        encoding="utf-8",
    )
    with pytest.raises(
        KnowledgeSourceError,
        match=f"{MAX_KNOWLEDGE_DOCUMENTS}-document limit",
    ):
        load_markdown_documents(tmp_path)


def test_loader_preserves_universal_newline_translation(tmp_path):
    (tmp_path / "windows.md").write_bytes(b"# Title\r\n\r\nBody line.\r\n")

    documents = load_markdown_documents(tmp_path)

    assert documents[0].content == "# Title\n\nBody line.\n"


def test_loader_does_not_descend_symlinked_directories(tmp_path, tmp_path_factory):
    (tmp_path / "a.md").write_text("# A\n\ninside", encoding="utf-8")
    inner = tmp_path / "inner"
    inner.mkdir()
    (inner / "c.md").write_text("# C\n\ninner", encoding="utf-8")
    # An alias to a directory inside the root is not descended,
    # so its documents are not double-counted.
    (tmp_path / "alias").symlink_to(inner, target_is_directory=True)
    # A link to a directory outside the root is likewise not
    # descended and does not make the corpus unavailable.
    outside = tmp_path_factory.mktemp("outside")
    (outside / "b.md").write_text("# B\n\noutside", encoding="utf-8")
    (tmp_path / "linkdir").symlink_to(outside, target_is_directory=True)

    documents = load_markdown_documents(tmp_path)

    assert [document.source for document in documents] == ["a.md", "inner/c.md"]


def test_loader_rejects_broken_symlink_escaping_root(tmp_path, tmp_path_factory):
    (tmp_path / "a.md").write_text("# A\n\ninside", encoding="utf-8")
    outside = tmp_path_factory.mktemp("outside")
    (tmp_path / "broken.md").symlink_to(outside / "missing.md")

    with pytest.raises(KnowledgeSourceError, match="escapes the knowledge root"):
        load_markdown_documents(tmp_path)
