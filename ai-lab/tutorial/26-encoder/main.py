# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/26-encoder/main.py
"""阶段 1-26：jsonable_encoder。

有些存储只收 JSON 兼容数据（dict/list/str/数字等），
Pydantic 模型和 datetime 这类对象进不去，需要先“编码”一遍。
注意它返回的仍是 Python 结构，不是 JSON 字符串。
"""

import json
from datetime import datetime

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()

# 假装这是一个只收 JSON 兼容数据的存储（比如某些 NoSQL）。
fake_db: dict[str, dict] = {}


# 模型里带 datetime，正是不能直接存进上面那个存储的类型。
class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None


@app.put("/items/{id}")
def update_item(id: str, item: Item):
    # 一行转换：模型变 dict，datetime 变 ISO 格式字符串。
    json_compatible_item_data = jsonable_encoder(item)
    # 转换后的结构可以直接存，也可以再喂给 json.dumps。
    fake_db[id] = json_compatible_item_data
    # 文档原例不返回内容，这里回显存入的数据方便观察转换结果。
    return json_compatible_item_data


@app.get("/items/{id}")
def read_item(id: str):
    # 取回时拿到的就是普通 dict，不再是 Item 模型。
    return fake_db.get(id)


@app.get("/items/{id}/json-text")
def read_item_as_json_text(id: str):
    # 演示两步的区别：encoder 给结构，dumps 才给字符串。
    data = fake_db.get(id)
    return {"json_text": json.dumps(data) if data is not None else None}
