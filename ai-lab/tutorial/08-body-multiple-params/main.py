# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/08-body-multiple-params/main.py
"""阶段 1 / 08-body-multiple-params：请求体多参数。

一个接口可以同时接收路径参数、查询参数和多个请求体参数；
多个 body 参数时，JSON 顶层按参数名分键。文档的变体
（混合参数、双模型、单值 body、再加查询、embed 嵌入）用不同路由共存。
"""

from typing import Annotated

from fastapi import Body, FastAPI, Path
from pydantic import BaseModel

app = FastAPI()


# 两个请求体模型：商品和用户，后面多个例子共用。
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None


class User(BaseModel):
    username: str
    full_name: str | None = None


# --- 混合使用：Path 约束路径参数，q 是查询参数，item 是可选请求体 ---
@app.put("/items-mixed/{item_id}")
async def update_item_mixed(
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=0, le=1000)],
    q: str | None = None,
    item: Item | None = None,
):
    # item 写成 Item | None 且默认 None，表示请求体可以不传；
    # 传了就校验，不传时 item 为 None。框架靠类型自动分辨三类参数。
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    if item:
        results.update({"item": item})
    return results


# --- 多个请求体参数：body 顶层按参数名分键 ---
@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item, user: User):
    # 请求体要写成 {"item": {...}, "user": {...}}，
    # 框架按参数名把两块分别填进两个模型。
    results = {"item_id": item_id, "item": item, "user": user}
    return results


# --- 请求体中的单一值：普通类型加 Body() 也进 body ---
@app.put("/items-singular/{item_id}")
async def update_item_singular(
    item_id: int, item: Item, user: User, importance: Annotated[int, Body()]
):
    # importance 本是 int，不标注的话会被当查询参数；
    # 套上 Body() 后它成为 body 顶层的一个键：{"importance": 5, ...}。
    results = {"item_id": item_id, "item": item, "user": user, "importance": importance}
    return results


# --- 多个请求体参数 + 查询参数，并给单值 body 加约束 ---
@app.put("/items-with-query/{item_id}")
async def update_item_with_query(
    *,
    item_id: int,
    item: Item,
    user: User,
    importance: Annotated[int, Body(gt=0)],
    q: str | None = None,
):
    # 裸 * 让后面全是关键字参数，方便把带默认值的 q 放最后；
    # Body(gt=0) 要求 importance 必须为正数。
    # q 仍是查询参数（?q=xxx），不进 body。
    results = {"item_id": item_id, "item": item, "user": user, "importance": importance}
    if q:
        results.update({"q": q})
    return results


# --- 嵌入单个请求体参数：embed=True 让单模型也带一层键名 ---
@app.put("/items-embed/{item_id}")
async def update_item_embed(
    item_id: int, item: Annotated[Item, Body(embed=True)]
):
    # 只有一个 body 参数时，默认 body 就是模型本身 {"name": ...}；
    # embed=True 后变成 {"item": {"name": ...}}，与多参数时的结构一致。
    results = {"item_id": item_id, "item": item}
    return results
