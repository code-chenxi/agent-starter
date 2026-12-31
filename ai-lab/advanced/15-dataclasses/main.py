# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/15-dataclasses/main.py
"""阶段 2 / 15-dataclasses：dataclass 支持。

标准库 dataclass 可以像 Pydantic 模型一样收请求体、做 response_model，
校验/序列化/文档都照常有——底层是 Pydantic 在帮忙转换。
但 dataclass 能做的事比 BaseModel 少，已有存量 dataclass 时用它最顺手，
新写模型仍优先 BaseModel。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/15-dataclasses/main.py`
"""

from dataclasses import dataclass, field

from fastapi import FastAPI

app = FastAPI()


# ---------- 用 dataclass 收请求体 ----------


# 和 BaseModel 一样：字段名+类型注解，有默认值的放后面。
@dataclass
class Item:
    name: str
    price: float
    description: str | None = None
    tax: float | None = None


# 参数类型直接写 dataclass，FastAPI 就按它解析、校验请求体；
# 返回 dataclass 实例也会被自动序列化成 JSON。
@app.post("/items/")
async def create_item(item: Item):
    return item


# ---------- 在 response_model 中使用 dataclass ----------


# 带可变默认值（list）时不能直接写 = []，所有实例会共享同一份；
# 要用 field(default_factory=list)，让每个实例拿到自己的空列表。
@dataclass
class ItemWithTags:
    name: str
    price: float
    tags: list[str] = field(default_factory=list)
    description: str | None = None
    tax: float | None = None


# response_model 写 dataclass 同样有效，它的字段会进 API 文档；
# 函数返回普通 dict 即可，框架按 response_model 转换、过滤多余字段。
@app.get("/items/next", response_model=ItemWithTags)
async def read_next_item():
    return {
        "name": "Island In The Moon",
        "price": 12.99,
        "description": "A place to be playin' and havin' fun",
        "tags": ["breater"],
    }


# ---------- 嵌套数据结构：pydantic.dataclasses 版本 ----------

# 嵌套组合时若自动文档出问题，可以换 pydantic.dataclasses 的 dataclass，
# 它是标准库版本的可直接替换实现；field 仍从标准库导入。
from pydantic.dataclasses import dataclass as pydantic_dataclass


@pydantic_dataclass
class NestedItem:
    name: str
    description: str | None = None


@pydantic_dataclass
class Author:
    name: str
    # 嵌套：作者名下挂一串物品，同样用 default_factory 给空列表。
    items: list[NestedItem] = field(default_factory=list)


# 请求体是 dataclass 的列表、响应模型是嵌套 dataclass，两头都行；
# 返回 dict 里嵌着 dataclass 列表，序列化也由框架包办。
@app.post("/authors/{author_id}/items/", response_model=Author)
async def create_author_items(author_id: str, items: list[NestedItem]):
    return {"name": author_id, "items": items}


# response_model 还能写成 list[Author] 这种组合注解；
# 这里用普通 def 也没问题，async 与否按需选。
@app.get("/authors/", response_model=list[Author])
def get_authors():
    # 返回的是纯 dict 列表，框架按 response_model 逐个转换。
    return [
        {
            "name": "Breaters",
            "items": [
                {
                    "name": "Island In The Moon",
                    "description": "A place to be playin' and havin' fun",
                },
                {"name": "Holy Buddies"},
            ],
        },
        {
            "name": "System of an Up",
            "items": [
                {
                    "name": "Salt",
                    "description": "The kombucha mushroom people's favorite",
                },
                {"name": "Pad Thai"},
                {
                    "name": "Lonely Night",
                    "description": "The mostests lonliest nightiest of allest",
                },
            ],
        },
    ]
