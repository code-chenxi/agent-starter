"""The knowledge index is cached between calls and rebuilt only
when the corpus signature (path, inode, size, mtime_ns, ctime_ns
per document) changes."""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

import app.rag.service as rag_service
from app.models.mock import MockModelClient
from app.rag import KnowledgeUnavailableError, RagService


@pytest.fixture
def load_counter(monkeypatch):
    real_load = rag_service.load_markdown_documents
    calls = []

    def counting_load(root):
        calls.append(root)
        return real_load(root)

    monkeypatch.setattr(rag_service, "load_markdown_documents", counting_load)
    return calls


def write_doc(root, name="guide.md", body="Run pytest to verify the suite."):
    (root / name).write_text(f"# Guide\n\n{body}\n", encoding="utf-8")


def test_repeated_status_and_query_load_once(tmp_path, load_counter):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())

    first = service.status()
    second = service.status()
    result = asyncio.run(service.query("pytest verify suite"))
    third = service.status()

    assert first == second == third
    assert first.status == "ready"
    assert first.documents == 1
    assert result.status == "answered"
    assert len(load_counter) == 1


def test_edit_is_picked_up_on_next_call(tmp_path, load_counter):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())
    assert service.status().documents == 1

    write_doc(tmp_path, body="Deploy with Docker Compose and a volume.")
    result = asyncio.run(service.query("Docker Compose volume"))

    assert result.status == "answered"
    assert "Docker Compose" in result.answer
    assert len(load_counter) == 2
    # The old content no longer answers.
    stale = asyncio.run(service.query("pytest verify suite"))
    assert stale.status == "insufficient_evidence"


def test_same_size_edit_with_restored_mtime_still_invalidates(
    tmp_path, load_counter
):
    write_doc(tmp_path, body="alpha beta gamma delta epsilon zeta")
    service = RagService(tmp_path, MockModelClient())
    assert service.status().status == "ready"
    path = tmp_path / "guide.md"
    original = path.stat()

    # Same byte length, and the original mtime is restored, so
    # only the ctime (which utime cannot set) can betray the edit.
    write_doc(tmp_path, body="omega theta kappa lambda sigma tau!")
    assert path.stat().st_size == original.st_size
    os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
    assert path.stat().st_mtime_ns == original.st_mtime_ns

    result = asyncio.run(service.query("omega theta kappa"))
    assert result.status == "answered"
    assert len(load_counter) == 2


def test_add_remove_and_rename_are_picked_up(tmp_path, load_counter):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())
    assert service.status().documents == 1

    write_doc(tmp_path, name="extra.md", body="Extra document about caching.")
    assert service.status().documents == 2

    (tmp_path / "extra.md").unlink()
    assert service.status().documents == 1

    (tmp_path / "guide.md").rename(tmp_path / "renamed.md")
    result = asyncio.run(service.query("pytest verify suite"))
    assert result.citations[0].source == "renamed.md"
    assert len(load_counter) == 4


def test_hidden_and_non_markdown_changes_do_not_invalidate(
    tmp_path, load_counter
):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())
    assert service.status().status == "ready"

    (tmp_path / ".hidden.md").write_text("# Hidden\n\nsecret", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("not markdown", encoding="utf-8")
    hidden_dir = tmp_path / ".drafts"
    hidden_dir.mkdir()
    (hidden_dir / "draft.md").write_text("# Draft\n\nwip", encoding="utf-8")

    assert service.status().documents == 1
    assert len(load_counter) == 1


def test_unavailable_corpus_is_not_cached_and_recovers(
    tmp_path, load_counter
):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())
    assert service.status().status == "ready"

    oversized = tmp_path / "huge.md"
    oversized.write_bytes(b"# Huge\n\n" + b"x" * (1024 * 1024))
    assert service.status().status == "unavailable"
    with pytest.raises(KnowledgeUnavailableError):
        asyncio.run(service.query("pytest verify suite"))

    oversized.unlink()
    assert service.status().status == "ready"
    result = asyncio.run(service.query("pytest verify suite"))
    assert result.status == "answered"


def test_escaping_symlink_is_not_cached_and_recovers(tmp_path, tmp_path_factory):
    write_doc(tmp_path)
    service = RagService(tmp_path, MockModelClient())
    assert service.status().status == "ready"

    outside = tmp_path_factory.mktemp("outside") / "secret.md"
    outside.write_text("# Secret\n\noutside the root", encoding="utf-8")
    link = tmp_path / "linked.md"
    link.symlink_to(outside)
    assert service.status().status == "unavailable"

    link.unlink()
    assert service.status().status == "ready"


def test_missing_directory_then_created_is_picked_up(tmp_path, load_counter):
    root = tmp_path / "knowledge"
    service = RagService(root, MockModelClient())
    assert service.status().status == "empty"
    assert service.status().status == "empty"

    root.mkdir()
    write_doc(root)
    status = service.status()
    assert status.status == "ready"
    assert status.documents == 1


def test_concurrent_callers_share_one_build(tmp_path, load_counter):
    write_doc(tmp_path)
    write_doc(tmp_path, name="extra.md", body="Extra document about caching.")
    service = RagService(tmp_path, MockModelClient())

    with ThreadPoolExecutor(max_workers=8) as pool:
        statuses = list(pool.map(lambda _: service.status(), range(32)))

    assert all(status.status == "ready" for status in statuses)
    assert all(status.documents == 2 for status in statuses)
    assert len(load_counter) == 1
