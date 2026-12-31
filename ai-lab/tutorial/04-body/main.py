# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/04-body/main.py
"""阶段 1 / 04-body：请求体。

用 Pydantic 的 BaseModel 定义请求体结构，函数参数标注为该模型后，
框架会自动读取 JSON 请求体、校验字段并转成模型对象。
文档的几个版本（原样返回、算含税价、加路径参数、再加查询参数）
用不同路由/方法共存；模型定义只保留一份。
"""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


# 请求体模型：字段名+类型就是接口约定，类似 Java 的 DTO。
# 没给默认值的字段必填；给了 = None 的可不传。
class Item(BaseModel):
    name: str  # 必填字符串
    description: str | None = None  # 可选，缺省为 None
    price: float  # 必填数字，传整数也会被转成 float
    tax: float | None = None  # 可选税额


# --- 基础版：把模型声明为参数，请求体就自动被解析进来 ---
@app.post("/items/")
async def create_item(item: Item):
    # item 已经是校验通过的 Item 对象；直接 return 它，
    # 框架会序列化回 JSON。字段缺失或类型不对时先返回 422。
    return item


# --- 使用模型：像普通对象一样读属性、转 dict 再加工 ---
# 文档里这版也挂在 POST /items/，与基础版冲突，故换一条路径。
@app.post("/items-with-tax/")
async def create_item_with_tax(item: Item):
    # model_dump() 把模型转成普通 dict，方便增删字段后返回。
    item_dict = item.model_dump()
    if item.tax is not None:
        # 有税额时额外算一个含税价塞进结果。
        price_with_tax = item.price + item.tax
        item_dict.update({"price_with_tax": price_with_tax})
    return item_dict


# --- 请求体 + 路径参数：路径里的是 id，body 里的是商品 ---
@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    # 两类参数靠“是否出现在路径中 + 是否为模型类型”自动区分；
    # **item.model_dump() 把商品字段平铺进结果 dict。
    return {"item_id": item_id, **item.model_dump()}


# --- 请求体 + 路径参数 + 查询参数：三者可以同时出现 ---
# 文档里这版与上一版同为 PUT /items/{item_id}，这里加后缀区分。
@app.put("/items-with-query/{item_id}")
async def update_item_with_query(item_id: int, item: Item, q: str | None = None):
    # q 不在路径里、又是简单类型，所以是可选查询参数。
    result = {"item_id": item_id, **item.model_dump()}
    if q:
        result.update({"q": q})
    return result
