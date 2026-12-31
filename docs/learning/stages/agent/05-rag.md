# 05 RAG 检索增强生成

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/05-rag/main.py`。项目落点：`app/rag/`。

## 目标

- 说清并实现链路：加载 → 切块 → 检索 → 带引用生成 → 无证据拒答；
- 安全加载本地 Markdown，切块保留出处；
- 用中文 bigram + BM25 做词法检索；
- 引用可校验，无效引用剔除、没证据不编造。

## 必要概念

### 检索流水线

RAG（Retrieval-Augmented Generation）：模型不知道私有文档，先检索相关块、连出处塞进提示、只依据证据回答并标引用；找不到证据明确拒答。本项目先不上向量库——出处与拒答做对是可信度地基，与检索算法无关。`app/rag/service.py` 的 `RagService.query()` 串全程：加载索引（缓存）→ 检索 top-k → 选上下文拼提示 → 调模型 → 校验引用组装 `RagQueryResult`。语料默认 `docs/knowledge/`（`AGENT_KNOWLEDGE_DIR` 可配），接口 `GET /knowledge/status`、`POST /knowledge/query`。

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

### 安全加载与切块保留出处

`load_markdown_documents()` 校验真实路径仍在知识根目录内（符号链接逃逸是真实攻击面）、跳过隐藏路径、忽略空文件。`chunk_document()` 按章节切块：代码围栏里的 `#` 不是标题；长章节窗口切分带重叠（跨切口句子两边都不完整就检索不到）；每块保留来源文件、标题、字符偏移；块编号由内容派生、重复运行稳定（随机编号让引用与评估对不上）。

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

### 中文 bigram 与 BM25

中文没空格：整句当一词匹配不上，单字太泛。双字组把连续汉字切成相邻两字（「启动命令」→ 启动/动命/命令）。`app/rag/retriever.py` 的 `tokenize()` 是查询与文档共用的唯一分词，两边不一致永远对不上。BM25 打分：词频越高分越高（但饱和）、稀有词权重高（IDF）、长块长度归一——「含查询稀有词的短块最相关」。固有边界：无共同词的同义改写会漏检，那是向量检索补的位置；出处/引用/拒答纪律换算法不变。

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

### 引用校验与拒答

提示要求只依据给定块回答并标引用标记；`_ground_answer()` 对照检索结果校验：编造的引用剔除、无有效证据不放行。检索为空不调模型，直接 `insufficient_evidence` + `citations=[]`——拒答是正常结果不是报错；只有语料为空/不可读才 409/503。引用要齐：来源、标题、片段、偏移。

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

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例，对照切块出处、bigram+BM25 命中、引用、拒答、编号稳定五组断言：`python agent-lab/05-rag/main.py`。
2. `app/rag/chunker.py`：安全加载（真实路径校验、跳隐藏/空文件）+ 按章节切块（围栏感知、长章重叠窗口、保留来源/标题/偏移、内容派生编号）。
3. `app/rag/retriever.py`：`tokenize()`（中文 bigram、英文停用词）+ `BM25Retriever.search(question, top_k)`。
4. `app/rag/service.py` + `models.py`：`RagService.query()` / `status()`、上下文选择、引用校验、拒答；接 `GET /knowledge/status` 与 `POST /knowledge/query`。
5. 往知识目录加一篇带代码围栏与多级标题的 Markdown，查切块标题与偏移；再构造同义改写问题让词法检索漏检，记录现象。
6. 固定 10 题评估（含 2 题不可回答）跑 `app/rag/evaluation/` runner，保存基线。

## 验收标准

- [ ] 示例断言全过；同一语料切块两次，块编号逐一相同；
- [ ] `curl -s http://127.0.0.1:8000/knowledge/status` 为 ready，文档数与块数非零；
- [ ] 语料内问题 `POST /knowledge/query` 返回 answered，引用来源/标题/片段/偏移齐全且能在原文核对；
- [ ] 语料外问题返回 `insufficient_evidence` 且 `citations=[]`，且未调用模型（model_calls=0）；
- [ ] 知识目录外的符号链接文件不被加载；
- [ ] 10 题固定评估逐题有检索与拒答结果；`.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- RAG 评估调优：建 20 条问答评估集，测召回与回答正确率，调切分大小/top-k 前后对比。
- 引用溯源：回答每段标注来源文档与位置，点开能看到原文。
- 增量更新：文档改了只重建变化部分，旧版本答案不再出现。

验收：有评估数字且调优后有提升；引用可核对；改文档后答案随之更新。

## 常见坑

- 符号链接逃逸不校验；切块丢来源/标题/偏移；块编号随机。
- 引用不校验照单全收；没证据硬答；把拒答做成报错。
- 代码块里的 `#` 当标题；窗口无重叠跨切口丢句子。
- 查询与文档分词不一致；引用只给文件名。
- 评估只放可回答题；指望词法检索懂同义改写。
