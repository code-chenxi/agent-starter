# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/44-server-sent-events/main.py
"""阶段 1 第 44 节：服务器发送事件 SSE。

和 JSON Lines 类似也是 yield 逐条发，但走 text/event-stream 格式，
浏览器用 EventSource 就能直接订阅。框架自带保活 ping、
Cache-Control: no-cache 和 X-Accel-Buffering: no 防代理缓冲。
"""

from collections.abc import AsyncIterable, Iterable
from typing import Annotated

from fastapi import FastAPI, Header
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    """基础版每条事件的数据形状。"""

    name: str
    description: str | None


class PricedItem(BaseModel):
    """带价格的版本，用在事件字段/续传演示里。"""

    name: str
    price: float


items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

priced_items = [
    PricedItem(name="Plumbus", price=32.99),
    PricedItem(name="Portal Gun", price=999.99),
    PricedItem(name="Meeseeks Box", price=49.99),
]


# 基础四种写法：response_class 决定走 SSE 格式，
# yield 的对象会被编码成 JSON 放进事件的 data: 字段。
@app.get("/items/stream", response_class=EventSourceResponse)
async def sse_items() -> AsyncIterable[Item]:
    for item in items:
        yield item


@app.get("/items/stream-no-async", response_class=EventSourceResponse)
def sse_items_no_async() -> Iterable[Item]:
    # 普通 def 也行，框架保证不阻塞事件循环。
    for item in items:
        yield item


@app.get("/items/stream-no-annotation", response_class=EventSourceResponse)
async def sse_items_no_annotation():
    # 不写注解时用通用编码器转换，少了校验和文档。
    for item in items:
        yield item


@app.get("/items/stream-no-async-no-annotation", response_class=EventSourceResponse)
def sse_items_no_async_no_annotation():
    for item in items:
        yield item


# 进阶：yield ServerSentEvent，自己控制 event/id/retry/comment 字段。
@app.get("/items/stream-events", response_class=EventSourceResponse)
async def stream_items_with_events() -> AsyncIterable[ServerSentEvent]:
    yield ServerSentEvent(comment="stream of item updates")  # 注释行，客户端忽略
    for i, item in enumerate(priced_items):
        yield ServerSentEvent(
            data=item,  # data 会被 JSON 编码
            event="item_update",  # 事件名，前端按名监听
            id=str(i + 1),  # 事件编号，断线续传靠它
            retry=5000,  # 建议客户端断线后等 5 秒重连
        )


# 原始数据：raw_data 不做 JSON 编码，适合日志行或 [DONE] 这类哨兵值。
# 注意 data 与 raw_data 互斥，一条事件只能用一个。
@app.get("/logs/stream", response_class=EventSourceResponse)
async def stream_logs() -> AsyncIterable[ServerSentEvent]:
    logs = [
        "2025-01-01 INFO  Application started",
        "2025-01-01 DEBUG Connected to database",
        "2025-01-01 WARN  High memory usage detected",
    ]
    for log_line in logs:
        yield ServerSentEvent(raw_data=log_line)


# 断线续传：浏览器重连时带上 Last-Event-ID 头，
# 服务端从下一条接着发，不重复也不丢失。
@app.get("/items/stream-resume", response_class=EventSourceResponse)
async def stream_items_resume(
    last_event_id: Annotated[int | None, Header()] = None,
) -> AsyncIterable[ServerSentEvent]:
    start = last_event_id + 1 if last_event_id is not None else 0
    for i, item in enumerate(priced_items):
        if i < start:
            continue  # 已经发过的跳过
        yield ServerSentEvent(data=item, id=str(i))


class Prompt(BaseModel):
    text: str


# SSE 不限于 GET：POST 也能流式回，聊天类接口常用这种形状。
@app.post("/chat/stream", response_class=EventSourceResponse)
async def stream_chat(prompt: Prompt) -> AsyncIterable[ServerSentEvent]:
    for word in prompt.text.split():
        yield ServerSentEvent(data=word, event="token")
    yield ServerSentEvent(raw_data="[DONE]", event="done")  # 结束哨兵
