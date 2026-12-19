# Week 7: Minimal RAG

Period: 2026-12-19. Budget: 4–5 hours.
Goal: retrieve local Markdown knowledge with deterministic provenance, generate
grounded answers, and abstain when the documents do not contain enough evidence.

**Status: Complete.** All five tasks and five acceptance checks passed on
2026-12-19 with **161 offline tests**.

## Tasks

- [x] W07-T01（[Issue #117](https://github.com/code-chenxi/agent-starter/issues/117) /
  [PR #122](https://github.com/code-chenxi/agent-starter/pull/122)）Load Markdown
  documents safely and build source-aware chunks.
- [x] W07-T02（[Issue #118](https://github.com/code-chenxi/agent-starter/issues/118) /
  [PR #123](https://github.com/code-chenxi/agent-starter/pull/123)）Build the
  Chinese-aware BM25 retriever, snippets, and citations.
- [x] W07-T03（[Issue #119](https://github.com/code-chenxi/agent-starter/issues/119) /
  [PR #124](https://github.com/code-chenxi/agent-starter/pull/124)）Add grounded
  answers, citation validation, abstention, and the knowledge API.
- [x] W07-T04（[Issue #120](https://github.com/code-chenxi/agent-starter/issues/120) /
  [PR #125](https://github.com/code-chenxi/agent-starter/pull/125)）Add the fixed
  10-question retrieval evaluation and Week 7 baseline.
- [x] W07-T05（[Issue #121](https://github.com/code-chenxi/agent-starter/issues/121) /
  [PR #126](https://github.com/code-chenxi/agent-starter/pull/126)）Verify the
  offline suite and document the complete RAG workflow.

## Acceptance

- [x] Markdown documents can be loaded from a configurable knowledge directory.
- [x] Documents are split into deterministic, source-preserving chunks and
  retrieved with BM25.
- [x] Answers return source citations and the API exposes citations separately.
- [x] Ten fixed questions record retrieval and abstention results.
- [x] Missing evidence produces an explicit abstention with no fabricated
  citation.

## Retrieval Pipeline

1. `load_markdown_documents` recursively reads UTF-8 Markdown, skips hidden
   paths, ignores blank files, and rejects symlinks escaping the knowledge root.
2. `chunk_document` tracks fenced code blocks, sections, headings, exact
   character offsets, and stable content-derived IDs. Long sections use bounded
   windows with configurable overlap.
3. `BM25Retriever` tokenizes Latin words plus CJK bigrams, removes common
   English stopwords, applies BM25 ranking, and breaks ties by chunk ID.
4. `RagService` sends at most the requested top-k numbered sources to a real
   model client. In offline mock mode it returns a deterministic extractive
   answer from the top chunk without network access.
5. Citation markers are checked against retrieved references. Invalid markers
   are removed; if a model omits all citations, the response attaches the top
   retrieved source. Empty retrieval returns `insufficient_evidence` without
   calling the model.

This stage deliberately remains lexical: no embedding model, vector database,
hybrid search, or reranker is required.

## API

- `GET /knowledge/status` reports `ready`, `empty`, or `unavailable`, plus
  document/chunk counts and retriever settings.
- `POST /knowledge/query` accepts `question` and optional `top_k` (`1–8`).
- Answerable queries return `status="answered"` and a `citations` list.
- No-match queries return `status="insufficient_evidence"` with `citations=[]`.
- An empty/missing corpus returns HTTP 409 `KNOWLEDGE_BASE_EMPTY`; unsafe or
  unreadable sources return HTTP 503 `KNOWLEDGE_UNAVAILABLE`.

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s http://127.0.0.1:8000/knowledge/status
curl -s -X POST http://127.0.0.1:8000/knowledge/query \
  -H "content-type: application/json" \
  -d '{"question":"How is evaluation cost calculated?","top_k":3}'
```

The default source directory is `knowledge/`; set `AGENT_KNOWLEDGE_DIR` to use a
different directory. The repository includes a small `knowledge/quickstart.md`
demo corpus.

## Retrieval Evaluation

`evaluation/rag_corpus/` contains a multilingual fixture corpus with multiple
documents and headings. `evaluation/rag_questions.json` contains ten fixed
questions: eight answerable questions with expected source/heading evidence and
two unanswerable questions.

```bash
.venv/bin/python -m app.rag.evaluation \
  --json-output docs/reports/week7-rag-baseline.json \
  --markdown-output docs/reports/week7-rag-baseline.md
```

The report records top-k retrieval rate, expected-evidence hit rate, abstention
accuracy, per-question latency, and the top returned evidence.

## Run and Verify

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19:

- `161 passed`, with only the existing Starlette/httpx deprecation warning.
- RAG retrieval evaluation `10/10` passed.
- Top-k rate `8/8`, expected-evidence hit rate `8/8`, abstention accuracy
  `10/10`.
- Baseline: `docs/reports/week7-rag-baseline.md`.

## Current Limits

- Retrieval is lexical and depends on token overlap; paraphrases without shared
  terms can be missed.
- The small local corpus is reloaded per query and there is no document upload
  endpoint.
- The stopword list covers common English words; Chinese uses character bigrams
  without a Chinese stopword dictionary.
- Offline answer generation is extractive rather than an independent summarizer.
