# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/17-response-model/main.py
"""阶段 1-17 响应模型：声明"响应长什么样"，框架据此过滤和校验输出。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/17-response-model/main.py
核心思想：入参模型和出参模型分开，密码这类字段靠类型声明挡在响应外，
而不是靠手动删字段。
"""

from typing import Any

from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, EmailStr

app = FastAPI()


class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []


# 写法一：直接把返回类型注解写成模型。
# 框架会按 Item 校验并序列化返回值，模型外的字段不会出现在响应里。
@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item


# 返回注解也可以是模型列表，响应就是一个 JSON 数组。
@app.get("/items/")
async def read_items() -> list[Item]:
    return [
        Item(name="Portal Gun", price=42.0),
        Item(name="Plumbus", price=32.0),
    ]


# 写法二：在装饰器里写 response_model，函数注解退回 Any。
# 效果和写法一一样；两者都写时以 response_model 为准。
# 这种写法适合函数实际返回 dict 等"不完全是模型"的对象时。
@app.post("/items/response-model/", response_model=Item)
async def create_item_response_model(item: Item) -> Any:
    return item


@app.get("/items/response-model/", response_model=list[Item])
async def read_items_response_model() -> Any:
    # 返回的是普通 dict 列表，框架会逐个按 Item 校验、补默认值再输出。
    return [
        {"name": "Portal Gun", "price": 42.0},
        {"name": "Plumbus", "price": 32.0},
    ]


# 反面教材（只为对照，生产环境别这么写）：
# 入参出参用同一个模型，密码会原样出现在响应里。
class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None


@app.post("/user/unsafe/")
async def create_user_unsafe(user: UserIn) -> UserIn:
    return user


# 正面写法：单独定义出参模型 UserOut，里面根本没有 password 字段，
# 哪怕函数把整个 user 对象 return 出去，密码也出不来。
class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None


@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user


# 同一思路的继承版：公共字段放基类，入参模型多一个 password，
# 返回注解写基类，过滤效果相同，还少写一遍字段。
class BaseUser(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None


class UserInInherited(BaseUser):
    password: str


@app.post("/user/inherited/")
async def create_user_inherited(user: UserInInherited) -> BaseUser:
    return user


# 直接返回 Response 对象时，注解写 Response，
# 框架不再做响应模型那套校验过滤，原样把响应发出去。
@app.get("/portal")
async def get_portal(teleport: bool = False) -> Response:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return JSONResponse(content={"message": "Here's your interdimensional portal."})


# 注解也可以直接写 Response 的子类，语义更明确。
@app.get("/teleport")
async def get_teleport() -> RedirectResponse:
    return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")


# 混合返回（有时 Response、有时 dict）时注解写联合类型。
# 注意：Response | dict 不是合法的响应模型类型，只写注解不加
# response_model=None 的话应用启动就会报错（文档说的"无效注解"就是这种），
# 所以这里必须把响应模型生成关掉。
@app.get("/portal/mixed", response_model=None)
async def get_portal_mixed(teleport: bool = False) -> Response | dict:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return {"message": "Here's your interdimensional portal."}


# 如果联合注解让框架生成响应模型时犯难，可以显式 response_model=None 关掉它。
@app.get("/portal/no-model", response_model=None)
async def get_portal_no_model(teleport: bool = False) -> Response | dict:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return {"message": "Here's your interdimensional portal."}


# ---- 响应编码参数：控制哪些字段出现在 JSON 里 ----


# 这个模型带默认值：description 默认 None、tax 默认 10.5、tags 默认空列表。
class ItemWithDefaults(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5
    tags: list[str] = []


# 假装是数据库里存的原始数据：foo 没存可选字段，
# bar 存了真实值，baz 存的值恰好和默认值一样。
items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}


# exclude_unset：只输出"显式设置过"的字段。
# foo 只回 name/price；baz 虽然值等于默认值，但因为是显式存的，照样输出。
@app.get(
    "/items/{item_id}/exclude-unset",
    response_model=ItemWithDefaults,
    response_model_exclude_unset=True,
)
async def read_item_exclude_unset(item_id: str):
    return items[item_id]


# exclude_defaults：值等于默认值的字段一律不输出（不管是不是显式存的），
# 所以 baz 的 description/tax/tags 在这里会被省掉，和上面形成对照。
@app.get(
    "/items/{item_id}/exclude-defaults",
    response_model=ItemWithDefaults,
    response_model_exclude_defaults=True,
)
async def read_item_exclude_defaults(item_id: str):
    return items[item_id]


# exclude_none：值为 None 的字段不输出。
@app.get(
    "/items/{item_id}/exclude-none",
    response_model=ItemWithDefaults,
    response_model_exclude_none=True,
)
async def read_item_exclude_none(item_id: str):
    return items[item_id]


# ---- include / exclude：按字段名白名单/黑名单裁剪 ----


class ItemNoTags(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5


items_no_tags = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The Bar fighters", "price": 62, "tax": 20.2},
    "baz": {
        "name": "Baz",
        "description": "There goes my baz",
        "price": 50.2,
        "tax": 10.5,
    },
}


# include 是白名单：只留列出的字段。适合"只给名称和描述"的轻量接口。
# 注意 OpenAPI 文档里仍然是完整模型，所以正式项目更推荐拆多个模型。
@app.get(
    "/items/{item_id}/name",
    response_model=ItemNoTags,
    response_model_include={"name", "description"},
)
async def read_item_name(item_id: str):
    return items_no_tags[item_id]


# exclude 是黑名单：列出的字段不输出，其余照常。
@app.get(
    "/items/{item_id}/public",
    response_model=ItemNoTags,
    response_model_exclude={"tax"},
)
async def read_item_public_data(item_id: str):
    return items_no_tags[item_id]


# include/exclude 写成 list 也行，框架会转成 set，效果与上面两个接口相同。
@app.get(
    "/items/{item_id}/name-list",
    response_model=ItemNoTags,
    response_model_include=["name", "description"],
)
async def read_item_name_list(item_id: str):
    return items_no_tags[item_id]


@app.get(
    "/items/{item_id}/public-list",
    response_model=ItemNoTags,
    response_model_exclude=["tax"],
)
async def read_item_public_data_list(item_id: str):
    return items_no_tags[item_id]
