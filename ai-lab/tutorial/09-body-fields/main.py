# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/09-body-fields/main.py
"""阶段 1 / 09-body-fields：请求体字段 Field。

模型字段也能像 Query/Path 那样加校验和元数据，工具是 Pydantic 的 Field：
长度、数值范围、标题、描述等都写在字段定义里，校验与文档一并生效。
"""

from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class Item(BaseModel):
    name: str  # 普通必填字段，没有额外约束
    # Field(default=None, ...) 表示可选字段；
    # title 进文档，max_length=300 限制描述最长 300 字符，超长 422。
    description: str | None = Field(
        default=None, title="The description of the item", max_length=300
    )
    # price 必填（Field 里没给 default），gt=0 要求价格必须为正，
    # description 是给文档看的说明文字。
    price: float = Field(gt=0, description="The price must be greater than zero")
    tax: float | None = None  # 可选字段的简写：类型含 None 且默认 None


@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Annotated[Item, Body(embed=True)]):
    # 沿用上一节的 embed=True：请求体写成 {"item": {...}}；
    # 字段级校验（长度、gt）在填模型时自动执行。
    results = {"item_id": item_id, "item": item}
    return results
