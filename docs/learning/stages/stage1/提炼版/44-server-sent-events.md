# 服务器推送事件 SSE：浏览器原生流式（清单 阶段1 44-server-sent-events） ⭐

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/server-sent-events/ 。配套示例：`examples/stage1/44_server_sent_events.py`，详细版见 `../详细版/44-server-sent-events.md`。

## 一句话理解

SSE（Server-Sent Events）是浏览器原生支持的服务端推送格式：`text/event-stream`，前端用 `EventSource` 订阅，断线自动重连。
FastAPI 0.135 起原生支持：路由 yield 条目并声明 `response_class=EventSourceResponse`，其余和 JSON Lines 几乎一样。

## 核心要点

- **格式是字段块**：每个事件由 `data:`、`event:`、`id:`、`retry:` 等行组成，事件间空行分隔。data 里通常放 JSON 字符串。
- **两件套导入**：`from fastapi.sse import EventSourceResponse, ServerSentEvent`；路由加 `response_class=EventSourceResponse` 后 yield 即可。
- **yield 普通模型也行**：yield Pydantic 模型会自动 JSON 编码进 `data:` 字段；要带事件名/id 时 yield `ServerSentEvent(data=..., event=..., id=...)`。
- **raw_data 发原始文本**：`ServerSentEvent(raw_data="[DONE]")` 不做 JSON 编码，适合日志行和结束哨兵值；与 `data` 二选一，不能同时给。
- **断线重连带 Last-Event-ID**：浏览器重连时自动带上最后收到的事件 id 在 `Last-Event-ID` 头里，服务端据此续传，前提是每个事件都给了 id。
- **POST 也能 SSE**：SSE 不限于 GET。聊天类接口用 POST 带请求体、响应流式推 token，是常见组合（浏览器 EventSource 只支持 GET，POST 要用 fetch 手读流）。
- **EventSource 的限制**：原生 EventSource 不能自定义请求头（带不了 Authorization），认证要靠 Cookie；需要带 JWT 头时用 fetch 流式读取自己解析。

## 最小例子

```python
from collections.abc import AsyncIterable
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

app = FastAPI()

class Prompt(BaseModel):
    text: str

@app.post("/chat/stream", response_class=EventSourceResponse)
async def stream_chat(prompt: Prompt) -> AsyncIterable[ServerSentEvent]:
    for i, word in enumerate(prompt.text.split()):
        yield ServerSentEvent(data=word, event="token", id=str(i))
    yield ServerSentEvent(raw_data="[DONE]", event="done")
```

## 和 agent-starter 的关系

agent-starter 的网页聊天若用原生 EventSource，SSE 省去手写解析且自带重连；但 JWT 在 Authorization 头里带不过去，
要么改 Cookie 认证，要么前端 fetch 手读流。先想清认证方式再选 JSON Lines 还是 SSE，别写到一半推倒。

## 自测题

1. SSE 事件由哪些字段组成？
2. data 与 raw_data 区别？
3. EventSource 带不了 Authorization 头怎么办？

<details><summary>答案</summary>

1. data/event/id/retry/comment 等行，空行分隔事件。
2. data 做 JSON 编码，raw_data 原样发送，二选一。
3. 改 Cookie 认证，或用 fetch 流式读取手动解析。

</details>
