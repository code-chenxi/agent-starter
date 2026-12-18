"""阶段2 01-stream-data ⭐：纯文本 / NDJSON / SSE 三种流 + 错误事件 + 清理。"""
import json
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()
CLEANED = []

async def words():
    try:
        for w in ["你", "好", "，", "Agent"]:
            yield w
    finally:
        CLEANED.append("words")          # 正常结束/断连都会走到

@app.get("/stream-text")
def stream_text():
    return StreamingResponse(words(), media_type="text/plain",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

async def ndjson():
    for i in range(3):
        yield json.dumps({"i": i}, ensure_ascii=False) + "\n"

@app.get("/stream-ndjson")
def stream_ndjson():
    return StreamingResponse(ndjson(), media_type="application/x-ndjson")

async def sse(fail=False):
    try:
        for tok in ["逐", "字", "输出"]:
            yield f"data: {json.dumps({'token': tok}, ensure_ascii=False)}\n\n"
        if fail:
            raise RuntimeError("upstream down")
        yield "data: [DONE]\n\n"
    except RuntimeError:
        # 状态码已是 200，只能在流里发错误事件
        yield 'data: {"error": "upstream"}\n\n'

@app.get("/stream-sse")
def stream_sse(fail: bool = False):
    return StreamingResponse(sse(fail), media_type="text/event-stream")

if __name__ == "__main__":
    c = TestClient(app)
    r = c.get("/stream-text")
    assert r.text == "你好，Agent" and r.headers["x-accel-buffering"] == "no"
    lines = [json.loads(x) for x in c.get("/stream-ndjson").text.splitlines()]
    assert lines == [{"i": 0}, {"i": 1}, {"i": 2}]
    body = c.get("/stream-sse").text
    assert "逐" in body and body.rstrip().endswith("data: [DONE]")
    bad = c.get("/stream-sse", params={"fail": True})
    assert bad.status_code == 200 and '"error"' in bad.text
    assert CLEANED == ["words"]
    print("01-stream-data OK")
