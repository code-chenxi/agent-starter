# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/31-generate-clients/main.py
"""阶段 2 / 31-generate-clients：用 OpenAPI 规范生成客户端 SDK。

FastAPI 会把接口描述成标准的 OpenAPI（3.1 版）文档，生成器读这份
描述就能产出带类型提示的客户端代码，前后端不用再手抄字段。
选型上：多语言用 OpenAPI Generator，TypeScript 专用可选 Hey API，
更多生成器可在 OpenAPI.Tools 上找；注意工具必须支持 OpenAPI 3.1。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/31-generate-clients/main.py`
生成 TS 客户端（在前端项目里执行，需要 Node 环境）：
    npx @hey-api/openapi-ts -i http://localhost:8000/openapi.json -o src/client
"""

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.routing import APIRoute
from pydantic import BaseModel

# 文档分三步演进同一个应用：无标签 → 加标签 → 自定义操作 ID。
# 三步路径相同、放不进同一个 app，所以前两步各用一个工厂函数
# 返回独立应用，最终版作为模块级 app，这样每步的函数名都保持原样。


class Item(BaseModel):
    # 请求/响应都用模型声明，字段信息才会进 OpenAPI，
    # 生成的客户端才有自动补全和类型检查。
    name: str
    price: float


class ResponseMessage(BaseModel):
    message: str


class User(BaseModel):
    username: str
    email: str


def build_plain_app() -> FastAPI:
    """第一步：最朴素的版本，只有 items 两个接口、没有标签。"""
    plain_app = FastAPI()

    @plain_app.post("/items/", response_model=ResponseMessage)
    async def create_item(item: Item):
        return {"message": "item received"}

    @plain_app.get("/items/", response_model=list[Item])
    async def get_items():
        return [
            {"name": "Plumbus", "price": 3},
            {"name": "Portal Gun", "price": 9001},
        ]

    return plain_app


def build_tagged_app() -> FastAPI:
    """第二步：给接口打标签，再加一个 users 接口。

    生成器通常按标签拆分客户端，比如产出 ItemsService、UsersService，
    调用方按业务分组找方法，不用在一堆散方法里翻。
    """
    tagged_app = FastAPI()

    @tagged_app.post("/items/", response_model=ResponseMessage, tags=["items"])
    async def create_item(item: Item):
        return {"message": "Item received"}

    @tagged_app.get("/items/", response_model=list[Item], tags=["items"])
    async def get_items():
        return [
            {"name": "Plumbus", "price": 3},
            {"name": "Portal Gun", "price": 9001},
        ]

    @tagged_app.post("/users/", response_model=ResponseMessage, tags=["users"])
    async def create_user(user: User):
        return {"message": "User received"}

    return tagged_app


# 上面两个应用只用来对照 OpenAPI 长什么样，真正对外服务的是下面的 app。
app_plain = build_plain_app()
app_tagged = build_tagged_app()


def custom_generate_unique_id(route: APIRoute) -> str:
    """自定义操作 ID 的拼法：只用第一个标签 + 函数名。

    默认拼法会带上路径和方法，生成的方法名又长又重复
    （类似 createItemItemsPost）。改成「标签-函数名」后清爽很多，
    代价是唯一性要靠自己保证：每个接口都得有标签、且同标签下函数名不重。
    """
    return f"{route.tags[0]}-{route.name}"


# 把自定义函数传给 FastAPI，它同时决定 OpenAPI 的 operationId
# 和需要生成模型名时用的唯一 ID。
app = FastAPI(generate_unique_id_function=custom_generate_unique_id)


@app.post("/items/", response_model=ResponseMessage, tags=["items"])
async def create_item(item: Item):
    return {"message": "Item received"}


@app.get("/items/", response_model=list[Item], tags=["items"])
async def get_items():
    return [
        {"name": "Plumbus", "price": 3},
        {"name": "Portal Gun", "price": 9001},
    ]


@app.post("/users/", response_model=ResponseMessage, tags=["users"])
async def create_user(user: User):
    return {"message": "User received"}


def strip_tag_prefix(openapi_content: dict) -> dict:
    """预处理 OpenAPI：把 operationId 开头的「标签-」去掉。

    方法已经归在按标签拆分的 Service 下面了，名字里再带标签是重复信息。
    但 OpenAPI 里保留前缀能保证 ID 唯一，所以只在喂给生成器之前
    对导出的这份副本动手，不改应用本身。
    """
    for path_data in openapi_content["paths"].values():
        for operation in path_data.values():
            tag = operation["tags"][0]
            to_remove = f"{tag}-"
            operation_id = operation["operationId"]
            if operation_id.startswith(to_remove):
                operation["operationId"] = operation_id[len(to_remove):]
    return openapi_content


def preprocess_openapi_file(file_path: Path = Path("./openapi.json")) -> None:
    """把上面处理落到文件：读 openapi.json、改 ID、写回。

    用法：先把 http://localhost:8000/openapi.json 存成 ./openapi.json，
    跑一次这个函数，再让生成器读本地文件：
        npx @hey-api/openapi-ts -i ./openapi.json -o src/client
    这样生成的就是 get_items 这类干净方法名。
    （文档里还有一份 Node.js 版的同款脚本，这里只实现 Python 版。）
    """
    openapi_content = json.loads(file_path.read_text(encoding="utf-8"))
    strip_tag_prefix(openapi_content)
    file_path.write_text(json.dumps(openapi_content), encoding="utf-8")
