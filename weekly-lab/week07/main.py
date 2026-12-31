# 运行：python weekly-lab/week07/main.py
"""阶段 2 / 第 7 周：最小 RAG。

对应周记：docs/weekly/WEEK7.md
要点：本地 Markdown 切块后用词频打分检索；无证据时拒答，
回答必须带引用。语料默认在 docs/knowledge/。
"""

import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", text.lower())


def search(docs: dict[str, str], query: str, top_k: int = 2):
    """返回 [(文档名, 分数)]，只保留有命中的。"""
    query_terms = Counter(tokenize(query))
    scored = []
    for name, text in docs.items():
        terms = Counter(tokenize(text))
        score = sum(min(terms[t], c) for t, c in query_terms.items())
        if score:
            scored.append((name, score))
    return sorted(scored, key=lambda item: -item[1])[:top_k]


def answer(docs: dict[str, str], query: str) -> str:
    hits = search(docs, query)
    if not hits:
        return "知识库里没有相关内容，无法回答。"
    name = hits[0][0]
    return f"根据 {name}：{docs[name]}"


def main() -> None:
    docs = {
        "quickstart.md": "启动命令是 uvicorn app:app，端口 8000",
        "deploy.md": "用 Docker 部署，先构建镜像",
    }
    assert search(docs, "启动 端口")[0][0] == "quickstart.md"
    assert "quickstart.md" in answer(docs, "启动命令")
    assert "无法回答" in answer(docs, "量子物理")
    print("断言通过：第 7 周最小 RAG 检索与拒答")


if __name__ == "__main__":
    main()
