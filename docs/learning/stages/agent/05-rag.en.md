# 05 RAG Retrieval-Augmented Generation

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/05-rag/main.py`. Project landing spot: `app/rag/`.

## Goals

- Explain and implement the pipeline: load → chunk → retrieve → generate with citations → refuse to answer without evidence;
- Safely load local Markdown, with chunking preserving provenance;
- Use Chinese bigrams + BM25 for lexical retrieval;
- Citations are verifiable; invalid citations are removed, and nothing is made up without evidence.

## Necessary Concepts

### The Retrieval Pipeline

RAG (Retrieval-Augmented Generation): the model doesn't know your private documents, so first retrieve the relevant chunks, stuff them into the prompt along with their provenance, answer only based on the evidence with citations marked, and explicitly refuse to answer when no evidence is found. This project doesn't bring in a vector database yet — getting provenance and refusal right is the foundation of trustworthiness, independent of the retrieval algorithm. `RagService.query()` in `app/rag/service.py` threads the whole flow: load the index (cached) → retrieve top-k → select context and assemble the prompt → call the model → validate citations and assemble `RagQueryResult`. The corpus defaults to `docs/knowledge/` (configurable via `AGENT_KNOWLEDGE_DIR`), with APIs `GET /knowledge/status` and `POST /knowledge/query`.

```python
    async def query(self, question: str, *, top_k: int = 4) -> RagQueryResult:
        documents, chunks, retriever = self._load_index()
        del documents
        if not chunks:
            raise KnowledgeBaseEmptyError("knowledge base has no documents")
        hits = retriever.search(question, top_k=top_k)
        if not hits:
            return RagQueryResult(
                question=question,
                status="insufficient_evidence",
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                retrieved_count=0,
                model_calls=0,
                usage=ModelUsage(),
            )

        citations, context = self._select_context(hits)
```

### Safe Loading and Chunking with Provenance Preserved

`load_markdown_documents()` validates that the real path is still inside the knowledge root directory (symlink escape is a real attack surface), skips hidden paths, and ignores empty files. `chunk_document()` chunks by section: a `#` inside a code fence is not a heading; long sections are window-split with overlap (a sentence crossing a cut is incomplete on both sides and cannot be retrieved); each chunk preserves its source file, heading, and character offset; chunk ids are derived from content and stable across repeated runs (random ids make citations and evaluation fail to line up).

```python
def chunk_document(source: str, content: str) -> list[Chunk]:
    """按 Markdown 标题切块；编号由内容派生，重复运行稳定。"""
    chunks: list[Chunk] = []
    heading: str | None = None
    buffer: list[str] = []
    pos = 0          # 当前行在原文中的字符偏移
    chunk_start = 0  # 当前块正文的起始偏移

    def flush() -> None:
        text = "".join(buffer).strip()
        if text:
            digest = hashlib.sha256(
                f"{source}:{chunk_start}:{text}".encode()).hexdigest()[:12]
            chunks.append(Chunk(digest, source, heading, chunk_start, text))

    for line in content.splitlines(keepends=True):
        if line.startswith("# "):
            flush()
            heading, buffer = line[2:].strip(), []
            chunk_start = pos + len(line)
        else:
            if not buffer:
                chunk_start = pos
            buffer.append(line)
        pos += len(line)
    flush()
    return chunks
```

### Chinese Bigrams and BM25

Chinese has no spaces: treating a whole sentence as one word never matches, and single characters are too generic. Bigrams split consecutive Chinese characters into adjacent pairs ("启动命令" → 启动/动命/命令). `tokenize()` in `app/rag/retriever.py` is the single tokenizer shared by queries and documents; if the two sides disagree, they never line up. BM25 scoring: higher term frequency scores higher (but saturates), rare terms have high weight (IDF), and long chunks are length-normalized — "the short chunk containing the query's rare terms is the most relevant". Inherent boundary: synonymous rephrasings with no common words will be missed; that is where vector retrieval fills in; the provenance/citation/refusal discipline stays the same when the algorithm changes.

```python
def tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKC", text).lower()
    tokens: list[str] = []
    for match in TOKEN_PATTERN.finditer(normalized):
        value = match.group(0)
        if CJK_RUN.fullmatch(value):
            if len(value) == 1:
                tokens.append(value)
            else:
                tokens.extend(
                    value[index : index + 2]
                    for index in range(len(value) - 1)
                )
        else:
            if value not in ENGLISH_STOPWORDS:
                tokens.append(value)
    return tokens
```

### Citation Validation and Refusal

The prompt requires answering only based on the given chunks and marking citation markers; `_ground_answer()` validates against the retrieval results: fabricated citations are removed, and nothing passes without valid evidence. When retrieval is empty, the model is not called at all; it directly returns `insufficient_evidence` + `citations=[]` — refusing to answer is a normal result, not an error; only an empty/unreadable corpus gets a 409/503. Citations must be complete: source, heading, snippet, offset.

```python
def answer(retriever: BM25Retriever, query: str) -> dict:
    hits = retriever.search(query)
    if not hits:  # 没证据就拒答，不让模型自由发挥编造
        return {"status": "insufficient_evidence", "citations": []}
    chunk, _ = hits[0]
    return {
        "status": "answered",
        "text": f"根据 [{chunk.id}]：{chunk.text}",
        "citations": [{"id": chunk.id, "source": chunk.source,
                       "heading": chunk.heading, "start": chunk.start}],
    }
```

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example, comparing the five groups of assertions — chunk provenance, bigram+BM25 hits, citations, refusal, and stable ids: `python agent-lab/05-rag/main.py`.
2. `app/rag/chunker.py`: safe loading (real-path validation, skipping hidden/empty files) + chunking by section (fence-aware, overlapping windows for long sections, preserving source/heading/offset, content-derived ids).
3. `app/rag/retriever.py`: `tokenize()` (Chinese bigrams, English stopwords) + `BM25Retriever.search(question, top_k)`.
4. `app/rag/service.py` + `models.py`: `RagService.query()` / `status()`, context selection, citation validation, refusal; wire up `GET /knowledge/status` and `POST /knowledge/query`.
5. Add a Markdown file with code fences and multi-level headings to the knowledge directory, and check the chunk headings and offsets; then construct a synonymous-rephrasing question that lexical retrieval misses, and record the phenomenon.
6. Run the `app/rag/evaluation/` runner on a fixed 10-question evaluation (including 2 unanswerable questions) and save the baseline.

## Acceptance Criteria

- [ ] All assertions in the example pass; chunking the same corpus twice gives identical chunk ids one by one;
- [ ] `curl -s http://127.0.0.1:8000/knowledge/status` is ready, with non-zero document and chunk counts;
- [ ] For an in-corpus question, `POST /knowledge/query` returns answered, with complete citation source/heading/snippet/offset that can be verified against the original text;
- [ ] For an out-of-corpus question, it returns `insufficient_evidence` with `citations=[]`, and the model was not called (model_calls=0);
- [ ] A symlinked file outside the knowledge directory is not loaded;
- [ ] The fixed 10-question evaluation has retrieval and refusal results for each question; `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- RAG evaluation tuning: build a 20-item Q&A evaluation set, measure recall and answer accuracy, and compare before/after tuning chunk size / top-k.
- Citation traceability: each paragraph of the answer marks its source document and position, and clicking through shows the original text.
- Incremental updates: when a document changes, only rebuild the changed parts, and answers from the old version no longer appear.

Acceptance: there are evaluation numbers and tuning improves them; citations are verifiable; after changing a document, the answer updates accordingly.

## Common Pitfalls

- Not validating symlink escape; chunking dropping source/heading/offset; random chunk ids.
- Accepting citations without validation; forcing an answer without evidence; making refusal an error.
- Treating a `#` in a code block as a heading; windows without overlap losing sentences across cuts.
- Query and document tokenization disagreeing; citations giving only a filename.
- An evaluation containing only answerable questions; expecting lexical retrieval to understand synonymous rephrasings.
