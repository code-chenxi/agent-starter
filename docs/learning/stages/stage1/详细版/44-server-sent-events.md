# 服务器推送事件 SSE：浏览器原生流式（清单 阶段1 44-server-sent-events） ⭐

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/server-sent-events/ 。配套示例：`examples/stage1/44_server_sent_events.py`，提炼版见 `../提炼版/44-server-sent-events.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

SSE（Server-Sent Events）是浏览器原生支持的服务端推送格式：`text/event-stream`，前端用 `EventSource` 订阅，断线自动重连。
FastAPI 0.135 起原生支持：路由 yield 条目并声明 `response_class=EventSourceResponse`，其余和 JSON Lines 几乎一样。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

## 线缆格式长什么样

```text
event: token
id: 0
data: "计算"

event: token
id: 1
data: "结果"

event: done
data: [DONE]

```

每个事件是若干 `字段: 值` 行，空行表示事件结束。`data` 可多行（拼起来），`event` 是事件名（前端 `addEventListener("token", ...)` 按名订阅），`id` 给重连续传用，`retry` 告诉浏览器重连间隔毫秒数，冒号开头的行是注释（常用作心跳保活）。

## FastAPI 写法：两种 yield

```python
# 简单版：yield 模型，自动进 data 字段
@app.get("/items/stream", response_class=EventSourceResponse)
async def sse_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

# 完整版：yield ServerSentEvent 控制 event/id/retry
yield ServerSentEvent(data=item, event="item_update", id=str(i), retry=5000)
yield ServerSentEvent(comment="心跳")          # 注释行保活
yield ServerSentEvent(raw_data="[DONE]", event="done")
```

返回注解同样重要：`AsyncIterable[Item]` 让 FastAPI 校验序列化；`AsyncIterable[ServerSentEvent]` 则声明事件形状。同步 `def` 路由用 `Iterable[...]`，规则与 43 节一致。

## 重连续传：Last-Event-ID

```python
@app.get("/items/stream", response_class=EventSourceResponse)
async def stream_items(last_event_id: Annotated[int | None, Header()] = None):
    start = last_event_id + 1 if last_event_id is not None else 0
    ...
```

浏览器断线重连时自动在头里带最后收到的 id。服务端能续传的前提是事件可重放（数据还在、序号稳定）。Agent 生成流一般不可重放（模型不会重演同一段），重连只能重新生成或提示失败——给事件编 id 前先想清续传语义，别给前端假希望。

## 心跳与代理超时

长连接闲置时，代理和负载均衡会按空闲超时掐断。定期发注释行心跳（如每 15 秒 `ServerSentEvent(comment="ping")`）保持连接活跃，前端忽略注释即可。模型思考久、首 token 慢的场景尤其需要，否则用户看到的是连接被重置的报错。

## SSE 与 JSON Lines 怎么选

两者能力接近，差别在生态：SSE 有浏览器原生 EventSource（自动重连、按事件名订阅），但 GET only、不能带自定义头；JSON Lines 格式更简单、POST 天然、带头自由，但解析和重连要自己写。agent-starter 若前端用 fetch + JWT，走 JSON Lines 或 fetch 读 SSE 都顺；若做通知类推送且 Cookie 认证，SSE 原生最省事。选定一种贯穿项目，别两个接口两种流格式。

## 示例验证点

配套示例验证：POST 聊天流的响应 Content-Type 为 `text/event-stream`，文本含 `event: token` 与结束哨兵 `[DONE]`；带 `Last-Event-ID` 请求续传接口，只收到之后的事件。解析时按空行切事件、按行拆字段，和浏览器做的事一致。

## 常见坑

- 用原生 EventSource 又想带 JWT 头——带不了，提前选 Cookie 或 fetch 手读。
- 长连接不发心跳，被代理空闲超时掐断还以为是代码 bug。
- 给不可重放的生成流编 id 承诺续传，重连后内容对不上。
- `data` 与 `raw_data` 同时传，框架直接报错。
- 忘了 `response_class=EventSourceResponse`，yield 被当普通 JSON Lines 发出。

## 落到 agent-starter

agent-starter 流式二选一建议：主聊天接口用 POST + fetch 手读（能带 JWT、能传长 prompt），格式在 JSON Lines 与 SSE 间选一并写进接口文档；
若后续做「任务完成通知」这类服务端主动推送，再单独上 SSE + EventSource。无论哪种，事件模型（type 区分 text/tool_call/done/error）保持一致，前端渲染层可复用。

## 本章自检

1. SSE 心跳用什么形式？
2. 重连续传靠什么头？
3. POST SSE 适合什么场景？

<details><summary>答案</summary>

1. 注释行（冒号开头），如 ServerSentEvent(comment=...)。
2. Last-Event-ID，浏览器重连时自动带上。
3. 聊天类：请求体传 prompt，响应流式推 token。

</details>
