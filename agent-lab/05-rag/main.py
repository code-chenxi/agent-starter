# 运行：python agent-lab/05-rag/main.py
"""阶段 3 Agent 开发 · 05：RAG 检索增强生成（纯标准库）。

改编 weekly-lab/week07：切块保留来源/标题/偏移、中文双字组
（bigram）分词 + BM25 词法检索、引用校验、无证据拒答。
对应项目：app/rag/chunker.py 的 chunk_document /
load_markdown_documents、app/rag/retriever.py 的 tokenize /
BM25Retriever、app/rag/service.py 的 RagService.query。
"""

import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass


@dataclass
class Chunk:
    id: str
    source: str
    heading: str | None
    start: int  # 在原文中的字符偏移，引用可核对
    text: str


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


def tokenize(text: str) -> list[str]:
    """英文按词、中文按双字组；查询与文档必须共用同一分词。"""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    han = re.findall(r"[一-鿿]+", text)
    for run in han:
        tokens += [run[i:i + 2] for i in range(len(run) - 1)] or [run]
    return tokens


class BM25Retriever:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.term_freqs = [Counter(tokenize(c.text)) for c in chunks]
        self.doc_lens = [sum(tf.values()) for tf in self.term_freqs]
        self.avg_len = sum(self.doc_lens) / max(len(chunks), 1)
        doc_freq = Counter()
        for tf in self.term_freqs:
            doc_freq.update(tf.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5))
                    for t, df in doc_freq.items()}

    def search(self, query: str, top_k: int = 2) -> list[tuple[Chunk, float]]:
        scored = []
        for chunk, tf, length in zip(
                self.chunks, self.term_freqs, self.doc_lens):
            score = 0.0
            for term in tokenize(query):
                freq = tf.get(term, 0)
                if freq:
                    norm = 1 - self.b + self.b * length / self.avg_len
                    score += self.idf[term] * freq * (self.k1 + 1) / (
                        freq + self.k1 * norm)
            if score > 0:
                scored.append((chunk, score))
        return sorted(scored, key=lambda item: -item[1])[:top_k]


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


def main() -> None:
    docs = {
        "quickstart.md": "# 启动\n启动命令是 uvicorn，端口 8000。\n",
        "deploy.md": "# 部署\n用 Docker 构建镜像后部署，数据放命名卷。\n",
    }
    chunks = [c for name, text in docs.items()
              for c in chunk_document(name, text)]
    retriever = BM25Retriever(chunks)
    result = answer(retriever, "启动端口是多少")
    assert result["status"] == "answered"
    assert result["citations"][0]["source"] == "quickstart.md"
    assert answer(retriever, "量子物理")["status"] == "insufficient_evidence"
    # 编号稳定：同内容重切得到同 id，引用与评估可对齐
    again = chunk_document("quickstart.md", docs["quickstart.md"])
    assert again[0].id == chunks[0].id
    print("断言通过：切块出处、bigram+BM25 检索、引用、拒答、编号稳定")
    print("对照项目：app/rag/ 三件套与 POST /knowledge/query")


if __name__ == "__main__":
    main()
