# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/04-response-directly/main.py
"""阶段 2 / 04-response-directly：直接返回 Response 对象。

平时 return dict/模型，框架负责转换、校验、生成文档；
一旦直接 return 一个 Response，框架就原样发出、什么都不再加工，
自由度拉满的同时，数据对不对也全归你自己管。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/04-response-directly/main.py`
"""

from datetime import datetime

from fastapi import FastAPI, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()


# 场景一：想自己拼 JSONResponse，但手里的数据还不是 JSON 兼容类型。
# 模型里的 datetime 直接塞进 JSONResponse 会出问题，
# 先用 jsonable_encoder 把模型和特殊类型统一转成 dict/字符串等普通类型，
# 再把结果放进 JSONResponse 返回。
class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None


@app.put("/items/{id}")
def update_item(id: str, item: Item):
    json_compatible_item_data = jsonable_encoder(item)
    return JSONResponse(content=json_compatible_item_data)


# 场景二：要返回的根本不是 JSON，比如给老系统回一段 XML。
# 直接造一个 Response，把内容字符串放进去、media_type 写成 application/xml，
# 框架不会试图把它当 JSON 处理。
@app.get("/legacy/")
def get_legacy_data():
    data = """<?xml version="1.0"?>
    <shampoo>
    <Header>
        Apply shampoo here.
    </Header>
    <Body>
        You'll have to use soap here.
    </Body>
    </shampoo>
    """
    return Response(content=data, media_type="application/xml")


# 对照组：不直接返回 Response，而是用返回类型声明响应模型。
# 这样序列化交给 Pydantic 在 Rust 侧完成，通常比自己拼 JSONResponse 更快，
# 文档也能自动生成。文档里这个模型也叫 Item，这里改名以便和上面的共存。
class ResponseItem(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []


@app.post("/items/")
async def create_item(item: ResponseItem) -> ResponseItem:
    return item


@app.get("/items/")
async def read_items() -> list[ResponseItem]:
    return [
        ResponseItem(name="Portal Gun", price=42.0),
        ResponseItem(name="Plumbus", price=32.0),
    ]
