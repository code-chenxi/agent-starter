# 44-server-sent-events：POST 聊天流 + Last-Event-ID 续传
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi.sse import EventSourceResponse, ServerSentEvent
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
WORDS = ["计算", "结果", "是", "101"]


class Prompt(BaseModel):
    text: str


@app.post("/chat/stream", response_class=EventSourceResponse)
async def stream_chat(prompt: Prompt) -> AsyncIterable[ServerSentEvent]:
    for i, word in enumerate(prompt.text.split()):
        yield ServerSentEvent(data=word, event="token", id=str(i))
    yield ServerSentEvent(raw_data="[DONE]", event="done")


@app.get("/words/stream", response_class=EventSourceResponse)
async def stream_words(
        last_event_id: Annotated[int | None, Header()] = None
) -> AsyncIterable[ServerSentEvent]:
    start = last_event_id + 1 if last_event_id is not None else 0
    for i, word in enumerate(WORDS):
        if i >= start:
            yield ServerSentEvent(data=word, event="token", id=str(i))


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/chat/stream", json={"text": "计算 结果 是 101"})
    assert "text/event-stream" in r.headers["content-type"], r.headers
    assert "event: token" in r.text and "[DONE]" in r.text
    # 续传：已收到 id=1，只应收到 id=2、3 的事件
    r = client.get("/words/stream", headers={"Last-Event-ID": "1"})
    assert "id: 2" in r.text and "id: 3" in r.text and "id: 0" not in r.text
    print("44 OK：SSE 格式正确，Last-Event-ID 续传只发后续事件")
