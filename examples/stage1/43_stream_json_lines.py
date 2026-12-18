# 43-stream-json-lines：逐条 yield 结构化事件（模拟模型分片）
import asyncio
import json
from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()


class Chunk(BaseModel):
    seq: int
    type: str = "text"
    text: str


@app.post("/agent/stream")
async def stream_reply() -> AsyncIterable[Chunk]:
    for i, piece in enumerate(["计算", "结果", "是 101"]):
        await asyncio.sleep(0)  # 模拟模型逐块产出
        yield Chunk(seq=i, text=piece)
    yield Chunk(seq=3, type="done", text="")


@app.get("/items/stream")
def stream_items() -> Iterable[Chunk]:  # 同步版
    yield Chunk(seq=0, text="键盘")
    yield Chunk(seq=1, text="鼠标")


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/agent/stream")
    assert "application/jsonl" in r.headers["content-type"], r.headers
    chunks = [json.loads(line) for line in r.text.splitlines() if line.strip()]
    assert [c["text"] for c in chunks] == ["计算", "结果", "是 101", ""]
    assert chunks[-1]["type"] == "done"
    r = client.get("/items/stream")
    assert len([ln for ln in r.text.splitlines() if ln.strip()]) == 2
    print("43 OK：JSON Lines 逐行可解析，async 与同步版均可用")
