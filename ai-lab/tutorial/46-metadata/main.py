# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/46-metadata/main.py
"""阶段 1 第 46 节：元数据与文档地址。

标题、描述、版本、联系人、许可证都写在 FastAPI() 构造参数里，
自动文档（/docs、/redoc）和 OpenAPI 模式（/openapi.json）随之更新。
冲突的备选配置放在另外几个 app 对象里，与主 app 并存对照。
"""

from fastapi import FastAPI

# description 支持 Markdown，文档页会渲染标题、加粗和列表。
description = """
示例 API，用来演示元数据配置。

### Items

可以**读取物品**。

### Users

可以**读取用户**。
"""

# 标签元数据：给分组写说明，列表顺序就是文档里的显示顺序。
tags_metadata = [
    {
        "name": "users",
        "description": "用户相关操作，**登录**逻辑也归在这里。",
    },
    {
        "name": "items",
        "description": "物品管理，说明里可以写 _Markdown_。",
        "externalDocs": {
            "description": "外部文档链接",
            "url": "https://fastapi.tiangolo.com/",
        },
    },
]

app = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="一句话摘要，显示在标题下方。",
    version="0.0.1",  # 这是自己应用的版本，不是 OpenAPI 的版本
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        # identifier 用 SPDX 许可证表达式，与 url 二选一。
        "identifier": "Apache-2.0",
    },
    openapi_tags=tags_metadata,
)


@app.get("/items/", tags=["items"])
async def read_items():
    """主示例接口，归到 items 分组。"""
    return [{"name": "Katana"}]


@app.get("/users/", tags=["users"])
async def get_users():
    """归到 users 分组，文档里排在 items 前面（按元数据顺序）。"""
    return [{"name": "Harry"}, {"name": "Ron"}]


@app.get("/tagged/items/", tags=["items"])
async def get_tagged_items():
    """标签示例里的物品列表，单独路径避免和上面的 /items/ 冲突。"""
    return [{"name": "wand"}, {"name": "flying broom"}]


# ---- 备选一：许可证用 url 而不是 identifier ----
app_license_url = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="Deadpool's favorite app. Nuff said.",
    version="0.0.1",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)


@app_license_url.get("/items/")
async def read_items_license_url():
    return [{"name": "Katana"}]


# ---- 备选二：把 OpenAPI 模式挪到自定义地址 ----
app_custom_openapi = FastAPI(openapi_url="/api/v1/openapi.json")


@app_custom_openapi.get("/items/")
async def read_items_custom_openapi():
    return [{"name": "Foo"}]


# ---- 备选三：Swagger UI 换地址、关掉 ReDoc ----
app_custom_docs = FastAPI(docs_url="/documentation", redoc_url=None)


@app_custom_docs.get("/items/")
async def read_items_custom_docs():
    return [{"name": "Foo"}]


# ---- 备选四：彻底关掉 OpenAPI，连带两个文档 UI 一起消失 ----
app_no_openapi = FastAPI(openapi_url=None)


@app_no_openapi.get("/items/")
async def read_items_no_openapi():
    return [{"name": "Foo"}]
