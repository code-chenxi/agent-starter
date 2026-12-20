"""Deterministic Markdown ingestion with source-preserving chunking."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from app.rag.models import KnowledgeChunk, MarkdownDocument

HEADING_PATTERN = re.compile(r"^(#{1,6})[ \t]+(.+?)\s*#*\s*$")
FENCE_PATTERN = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")

# The corpus is reloaded and re-indexed on every knowledge
# status/query call, so loading must be bounded like the other
# operator-supplied loaders (#267/#271).  The shipped corpora
# are a few files of under 1 KiB each; 1 MiB is already roughly
# a thousand 800-character chunks in one document, and 500
# documents is far above a starter knowledge base.
MAX_KNOWLEDGE_DOCUMENT_BYTES = 1024 * 1024
MAX_KNOWLEDGE_DOCUMENTS = 500


class KnowledgeSourceError(Exception):
    """Raised when a Markdown corpus cannot be safely loaded."""


def _iter_sections(content: str) -> tuple[str | None, list[tuple[str | None, int, int]]]:
    sections: list[tuple[str | None, int, int]] = []
    current_heading: str | None = None
    content_start = 0
    position = 0
    document_title: str | None = None
    fence_character: str | None = None
    fence_length = 0

    for line in content.splitlines(keepends=True):
        line_start = position
        position += len(line)
        stripped = line.rstrip("\r\n")

        fence = FENCE_PATTERN.match(stripped)
        if fence_character is not None:
            if (
                fence
                and fence.group(1)[0] == fence_character
                and len(fence.group(1)) >= fence_length
            ):
                fence_character = None
                fence_length = 0
            continue
        if fence:
            fence_character = fence.group(1)[0]
            fence_length = len(fence.group(1))
            continue

        heading = HEADING_PATTERN.match(stripped)
        if heading:
            if content_start < line_start and content[content_start:line_start].strip():
                sections.append((current_heading, content_start, line_start))
            heading_text = heading.group(2).strip()
            if len(heading.group(1)) == 1 and document_title is None:
                document_title = heading_text
            current_heading = heading_text
            content_start = position

    if content_start < len(content) and content[content_start:].strip():
        sections.append((current_heading, content_start, len(content)))
    if not sections and content.strip():
        sections.append((None, 0, len(content)))
    return document_title, sections


def _chunk_id(
    document: MarkdownDocument,
    heading: str | None,
    start_offset: int,
    end_offset: int,
    content: str,
) -> str:
    identity = "\0".join(
        [
            document.source,
            heading or "",
            str(start_offset),
            str(end_offset),
            content,
        ]
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def _window_bounds(
    content: str,
    start: int,
    section_end: int,
    chunk_size: int,
) -> int:
    end = min(start + chunk_size, section_end)
    if end >= section_end:
        return end
    floor = start + max(1, chunk_size // 2)
    paragraph = content.rfind("\n\n", floor, end)
    line = content.rfind("\n", floor, end)
    boundary = max(paragraph, line)
    if boundary > start:
        return boundary
    return end


def chunk_document(
    document: MarkdownDocument,
    *,
    chunk_size: int = 800,
    overlap: int = 100,
) -> list[KnowledgeChunk]:
    if chunk_size < 50:
        raise ValueError("chunk_size must be at least 50 characters")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    document_title, sections = _iter_sections(document.content)
    title = document_title or document.title
    chunks: list[KnowledgeChunk] = []
    for heading, section_start, section_end in sections:
        start = section_start
        while start < section_end:
            end = _window_bounds(document.content, start, section_end, chunk_size)
            raw = document.content[start:end]
            leading = len(raw) - len(raw.lstrip())
            trailing = len(raw) - len(raw.rstrip())
            content_start = start + leading
            content_end = end - trailing
            content = document.content[content_start:content_end]
            if content:
                chunks.append(
                    KnowledgeChunk(
                        id=_chunk_id(
                            document,
                            heading,
                            content_start,
                            content_end,
                            content,
                        ),
                        source=document.source,
                        title=title,
                        heading=heading,
                        content=content,
                        start_offset=content_start,
                        end_offset=content_end,
                    )
                )
            if end >= section_end:
                break
            next_start = max(start + 1, end - overlap)
            while next_start < section_end and document.content[next_start].isspace():
                next_start += 1
            start = next_start
    return chunks


def load_markdown_documents(root: str | Path) -> list[MarkdownDocument]:
    root_path = Path(root)
    if not root_path.exists() or not root_path.is_dir():
        raise KnowledgeSourceError("knowledge root must be an existing directory")

    base = root_path.resolve()
    paths: list[Path] = []
    for candidate in root_path.rglob("*.md"):
        relative_parts = candidate.relative_to(root_path).parts
        if any(part.startswith(".") for part in relative_parts):
            continue
        resolved = candidate.resolve()
        if not resolved.is_relative_to(base):
            raise KnowledgeSourceError("document path escapes the knowledge root")
        if resolved.is_file():
            paths.append(candidate)
            if len(paths) > MAX_KNOWLEDGE_DOCUMENTS:
                # Fail during traversal, before reading any
                # content, instead of materializing an
                # unbounded corpus on every request.
                raise KnowledgeSourceError(
                    "knowledge base exceeds the "
                    f"{MAX_KNOWLEDGE_DOCUMENTS}-document limit"
                )

    documents: list[MarkdownDocument] = []
    for path in sorted(paths, key=lambda item: item.relative_to(root_path).as_posix()):
        source = path.relative_to(root_path).as_posix()
        try:
            with path.open("rb") as handle:
                # Read at most limit+1 bytes so an oversized
                # document is rejected without being read whole.
                raw = handle.read(MAX_KNOWLEDGE_DOCUMENT_BYTES + 1)
        except OSError as exc:
            raise KnowledgeSourceError(
                f"cannot read Markdown document: {source}"
            ) from exc
        if len(raw) > MAX_KNOWLEDGE_DOCUMENT_BYTES:
            raise KnowledgeSourceError(
                f"Markdown document exceeds the "
                f"{MAX_KNOWLEDGE_DOCUMENT_BYTES}-byte limit: {source}"
            )
        try:
            # Preserve read_text's universal-newline translation
            # so offsets and chunks match the unbounded loader.
            content = (
                raw.decode("utf-8")
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )
        except UnicodeError as exc:
            raise KnowledgeSourceError(
                f"cannot read Markdown document: {source}"
            ) from exc
        if not content.strip():
            continue
        heading, _ = _iter_sections(content)
        documents.append(
            MarkdownDocument(
                source=source,
                title=heading or path.stem,
                content=content,
            )
        )
    return documents


def index_markdown_directory(
    root: str | Path,
    *,
    chunk_size: int = 800,
    overlap: int = 100,
) -> list[KnowledgeChunk]:
    chunks: list[KnowledgeChunk] = []
    for document in load_markdown_documents(root):
        chunks.extend(
            chunk_document(
                document,
                chunk_size=chunk_size,
                overlap=overlap,
            )
        )
    return chunks
