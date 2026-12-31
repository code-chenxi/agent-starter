# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/27-body-updates/main.py
"""阶段 1-27：请求体更新 PUT / PATCH。

PUT 是整份替换：没传的字段会落回模型默认值，旧值就没了。
PATCH 是局部修改：只动请求里真正传了的字段，其余保持原样。
"""

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()


# 更新用模型字段全可选：PATCH 时允许只传其中一部分。
# tax 带默认值 10.5，正是 PUT 替换时容易“悄悄覆盖”旧值的例子。
class Item(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    tax: float = 10.5
    tags: list[str] = []


# 内存里的假数据，三条记录字段完整程度各不相同。
items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}


@app.get("/items/{item_id}", response_model=Item)
async def read_item(item_id: str):
    # 存的是 dict，response_model 会把它整理成 Item 的形状返回。
    return items[item_id]


@app.put("/items/{item_id}", response_model=Item)
async def update_item_put(item_id: str, item: Item):
    # PUT：把请求体编码后整份覆盖旧记录。
    # 若请求没带 tax，这里存进去的 tax 就是默认值 10.5，
    # bar 原来的 20.2 会被替换掉——这就是“替换”的含义。
    update_item_encoded = jsonable_encoder(item)
    items[item_id] = update_item_encoded
    return update_item_encoded


@app.patch("/items/{item_id}")
async def update_item_patch(item_id: str, item: Item) -> Item:
    # PATCH 第一步：取出已存数据，先还原成模型。
    stored_item_data = items[item_id]
    stored_item_model = Item(**stored_item_data)
    # 第二步：exclude_unset 只保留请求里显式传过的字段，
    # 没传的字段不会以默认值混进来覆盖旧值。
    update_data = item.model_dump(exclude_unset=True)
    # 第三步：在旧模型副本上叠加这几个字段，得到新模型。
    updated_item = stored_item_model.model_copy(update=update_data)
    # 第四步：转成可存储的 JSON 兼容结构后写回，再返回新模型。
    items[item_id] = jsonable_encoder(updated_item)
    return updated_item
