# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/25-path-operation-configuration/main.py
"""阶段 1-25：路径操作配置。

核心想法：状态码、分组、说明、弃用标记都写在装饰器上，
框架据此生成 OpenAPI，函数体只管业务本身。
同一路径的多种写法在本文件里拆成不同路由，避免互相覆盖。
"""

from enum import Enum

from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()


# 请求/响应共用的商品模型：tags 用 set 表示天然去重。
class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()


# --- 响应状态码：status_code 写在装饰器上，201 表示“已创建” ---
# 用 status 常量代替裸数字，读代码时不用背状态码表。
@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(item: Item) -> Item:
    # 原样返回即可，框架负责序列化并套上上面声明的状态码。
    return item


# --- 标签：tags 把接口在文档里分组，字符串写法最直接 ---
@app.post("/items-tags/", tags=["items"])
async def create_item_tagged(item: Item) -> Item:
    return item


@app.get("/items-tags/", tags=["items"])
async def read_items_tagged():
    return [{"name": "Foo", "price": 42}]


@app.get("/users-tags/", tags=["users"])
async def read_users_tagged():
    return [{"username": "johndoe"}]


# --- 用 Enum 管标签：大项目里避免标签字符串拼写漂移 ---
class Tags(Enum):
    items = "items"
    users = "users"


@app.get("/items-enum/", tags=[Tags.items])
async def get_items_enum():
    return ["Portal gun", "Plumbus"]


@app.get("/users-enum/", tags=[Tags.users])
async def read_users_enum():
    return ["Rick", "Morty"]


# --- summary / description：短标题 + 长说明，都进文档 ---
@app.post(
    "/items-summary/",
    summary="Create an item",
    description="Create an item with all the information, name, description, price, tax and a set of unique tags",
)
async def create_item_summary(item: Item) -> Item:
    return item


# --- 说明写进 docstring：长文本不用挤在装饰器里，支持 Markdown ---
@app.post("/items-docstring/", summary="Create an item")
async def create_item_docstring(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    # 注意 docstring 的缩进会被框架处理，内容照常写即可。
    return item


# --- response_description：专门描述“响应是什么”，与操作说明分开 ---
# 不写时框架自动填 "Successful response"，写了则以这里为准。
@app.post(
    "/items-response-desc/",
    summary="Create an item",
    response_description="The created item",
)
async def create_item_response_desc(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    return item


# --- deprecated：接口还在、能调，但文档里明确标成弃用 ---
@app.get("/items-deprecated-demo/", tags=["items"])
async def read_items_current():
    return [{"name": "Foo", "price": 42}]


@app.get("/users-deprecated-demo/", tags=["users"])
async def read_users_current():
    return [{"username": "johndoe"}]


@app.get("/elements/", tags=["items"], deprecated=True)
async def read_elements():
    # 弃用只是元数据标记，不影响实际调用，适合给调用方留迁移期。
    return [{"item_id": "Foo"}]
