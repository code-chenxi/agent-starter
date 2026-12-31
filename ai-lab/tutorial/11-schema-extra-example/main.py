# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/11-schema-extra-example/main.py
"""阶段 1 / 11-schema-extra-example：Schema 示例数据。

给接口配“示例值”，让 /docs 里预填好可直接试的请求体。文档给了四种放法：
模型级 json_schema_extra、字段级 Field(examples=...)、
Body(examples=[...]) 多个示例、Body(openapi_examples={...}) 带说明的示例。
四种写法各挂一条路由共存；示例只影响文档，不参与校验。
"""

from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


# --- 写法一：模型级示例，写在 model_config 的 json_schema_extra 里 ---
class ItemSchemaExtra(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

    # json_schema_extra 的内容会原样并入生成的 JSON Schema；
    # examples 是一个示例对象列表，文档 UI 会拿它预填请求体。
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                }
            ]
        }
    }


@app.put("/items-schema-extra/{item_id}")
async def update_item_schema_extra(item_id: int, item: ItemSchemaExtra):
    return {"item_id": item_id, "item": item}


# --- 写法二：字段级示例，每个字段用 Field(examples=[...]) 单独给 ---
class ItemFieldExamples(BaseModel):
    # examples 是列表，因为一个字段可以给多个候选示例值。
    name: str = Field(examples=["Foo"])
    description: str | None = Field(default=None, examples=["A very nice Item"])
    price: float = Field(examples=[35.4])
    tax: float | None = Field(default=None, examples=[3.2])


@app.put("/items-field-examples/{item_id}")
async def update_item_field_examples(item_id: int, item: ItemFieldExamples):
    # 字段示例会拼进 Schema，文档里看到的是组装后的整对象示例。
    return {"item_id": item_id, "item": item}


# --- 写法三：Body(examples=[...])，在参数处给整个请求体的示例 ---
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None


@app.put("/items-body-example/{item_id}")
async def update_item_body_example(
    item_id: int,
    item: Annotated[
        Item,
        Body(
            examples=[
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                }
            ],
        ),
    ],
):
    # 示例挂在参数上而非模型上，同一个模型在不同接口可以配不同示例。
    return {"item_id": item_id, "item": item}


# --- 写法三（多示例）：examples 列表里放多个，文档里可切换 ---
@app.put("/items-body-examples/{item_id}")
async def update_item_body_examples(
    *,
    item_id: int,
    item: Annotated[
        Item,
        Body(
            examples=[
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                },
                {
                    # price 写成字符串也能过：校验时会转成 float，
                    # 这个示例就是演示自动转换的。
                    "name": "Bar",
                    "price": "35.4",
                },
                {
                    # 这个示例故意写错（price 不是数字），
                    # 在文档里试发会看到 422，用来演示校验失败长什么样。
                    "name": "Baz",
                    "price": "thirty five point four",
                },
            ],
        ),
    ],
):
    return {"item_id": item_id, "item": item}


# --- 写法四：openapi_examples，OpenAPI 专属的带说明示例 ---
@app.put("/items-openapi-examples/{item_id}")
async def update_item_openapi_examples(
    *,
    item_id: int,
    item: Annotated[
        Item,
        Body(
            # 与 examples 的区别：这里是 dict，每个示例有名字、
            # summary（短标题）、description（长说明，支持 Markdown）
            # 和 value（真正的示例数据），文档 UI 会做成下拉选择。
            # 这是 OpenAPI 层面的结构，不进 JSON Schema。
            openapi_examples={
                "normal": {
                    "summary": "A normal example",
                    "description": "A **normal** item works correctly.",
                    "value": {
                        "name": "Foo",
                        "description": "A very nice Item",
                        "price": 35.4,
                        "tax": 3.2,
                    },
                },
                "converted": {
                    "summary": "An example with converted data",
                    "description": "FastAPI can convert price `strings` to actual `numbers` automatically",
                    "value": {
                        "name": "Bar",
                        "price": "35.4",
                    },
                },
                "invalid": {
                    "summary": "Invalid data is rejected with an error",
                    "value": {
                        "name": "Baz",
                        "price": "thirty five point four",
                    },
                },
            },
        ),
    ],
):
    return {"item_id": item_id, "item": item}
