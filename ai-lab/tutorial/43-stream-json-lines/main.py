# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/43-stream-json-lines/main.py
"""阶段 1 第 43 节：流式 JSON Lines。

不用 return 一次性给完，而是 yield 一条发一条；
响应体每行一个 JSON 对象，Content-Type 是 application/jsonl。
适合 LLM 输出、日志、遥测这类边产生边消费的数据。
"""

from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    """每行数据的形状；description 可为 null 但字段本身要出现。"""

    name: str
    description: str | None


items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]


# 写法一：异步 + 返回类型注解。框架会按 Item 校验、序列化并写进文档。
@app.get("/items/stream")
async def stream_items() -> AsyncIterable[Item]:
    for item in items:
        yield item  # 产出一条就发一条，不等全部准备好


# 写法二：普通 def + Iterable，框架在线程池里跑，不堵事件循环。
@app.get("/items/stream-no-async")
def stream_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item


# 写法三：异步但不写注解，框架用通用编码器把对象转成 JSON 行。
@app.get("/items/stream-no-annotation")
async def stream_items_no_annotation():
    for item in items:
        yield item


# 写法四：普通 def 且不写注解，最省事但少了校验与文档信息。
@app.get("/items/stream-no-async-no-annotation")
def stream_items_no_async_no_annotation():
    for item in items:
        yield item
