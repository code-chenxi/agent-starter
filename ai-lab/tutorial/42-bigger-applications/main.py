# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/42-bigger-applications/main.py
"""阶段 1 第 42 节：大型应用拆分。

文档把代码拆成 app/main.py、app/dependencies.py、app/routers/users.py、
app/routers/items.py、app/internal/admin.py 多个文件。
这里按要求收进单个 main.py：用 SimpleNamespace 模拟“模块”对象，
于是 users.router / items.router 的用法和多文件版一模一样，
也不会出现两个 router 变量互相覆盖的问题。
真实多文件版里对应写法：
- 相对导入：from .routers import items, users / from ..dependencies import ...
- 绝对导入：from app.routers import items, users
- pyproject 入口：[tool.fastapi] entrypoint = "app.main:app"
"""

from types import SimpleNamespace
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException


# ---------- 模拟 app/dependencies.py：全局共用的依赖 ----------

async def get_token_header(x_token: Annotated[str, Header()]):
    """校验 X-Token 请求头，不对就直接 400 拦下。"""
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


async def get_query_token(token: str):
    """校验查询参数 token，作为主应用的全局依赖。"""
    if token != "jessica":
        raise HTTPException(status_code=400, detail="No Jessica token provided")


dependencies = SimpleNamespace(
    get_token_header=get_token_header,
    get_query_token=get_query_token,
)


# ---------- 模拟 app/routers/users.py ----------

users_router = APIRouter()


@users_router.get("/users/", tags=["users"])
async def read_users():
    """用户列表；tags 决定它在文档里归到哪一组。"""
    return [{"username": "Rick"}, {"username": "Morty"}]


@users_router.get("/users/me", tags=["users"])
async def read_user_me():
    """固定路径要写在 /users/{username} 前面，免得被当成用户名。"""
    return {"username": "fakecurrentuser"}


@users_router.get("/users/{username}", tags=["users"])
async def read_user(username: str):
    """按用户名查单个用户。"""
    return {"username": username}


users = SimpleNamespace(router=users_router)


# ---------- 模拟 app/routers/items.py ----------
# 这一组接口共享 prefix、tags、dependencies、responses，
# 统一写在 APIRouter 上，省得每个接口重复声明。

items_router = APIRouter(
    prefix="/items",  # 所有路径自动带上 /items 前缀（结尾不加斜杠）
    tags=["items"],
    dependencies=[Depends(dependencies.get_token_header)],  # 整组都要验头
    responses={404: {"description": "Not found"}},  # 整组共享的响应说明
)

fake_items_db = {"plumbus": {"name": "Plumbus"}, "gun": {"name": "Portal Gun"}}


@items_router.get("/")
async def read_items():
    """实际路径是 /items/。"""
    return fake_items_db


@items_router.get("/{item_id}")
async def read_item(item_id: str):
    """实际路径是 /items/{item_id}，查不到抛 404。"""
    if item_id not in fake_items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"name": fake_items_db[item_id]["name"], "item_id": item_id}


@items_router.put(
    "/{item_id}",
    tags=["custom"],  # 在路由器标签之外再追加一个
    responses={403: {"description": "Operation forbidden"}},  # 再补一种响应
)
async def update_item(item_id: str):
    """只有 plumbus 允许更新，其余一律 403。"""
    if item_id != "plumbus":
        raise HTTPException(
            status_code=403, detail="You can only update the item: plumbus"
        )
    return {"item_id": item_id, "name": "The great Plumbus"}


items = SimpleNamespace(router=items_router)


# ---------- 模拟 app/internal/admin.py ----------
# 假设这是组织共享的路由器，自己不带前缀和鉴权，挂载时再补。

admin_router = APIRouter()


@admin_router.post("/")
async def update_admin():
    """挂到主应用后实际路径是 POST /admin/。"""
    return {"message": "Admin getting schwifty"}


admin = SimpleNamespace(router=admin_router)


# ---------- 路由器套路由器 ----------
# APIRouter 也能 include_router 另一个 APIRouter，先组装再挂主应用。

nested_router = APIRouter()


@nested_router.get("/ping")
async def nested_ping():
    return {"message": "pong"}


parent_router = APIRouter()
parent_router.include_router(nested_router, prefix="/nested", tags=["nested"])


# ---------- 模拟 app/main.py：组装主应用 ----------

def _unique_operation_id(route) -> str:
    """同一路由器挂多次时，用路径+函数名生成唯一 operationId 防重名警告。"""
    return f"{route.path_format}-{route.name}"


# 全局依赖：每个请求都要带 ?token=jessica。
app = FastAPI(
    dependencies=[Depends(dependencies.get_query_token)],
    generate_unique_id_function=_unique_operation_id,
)

app.include_router(users.router)
app.include_router(items.router)
# 包含时现补 prefix/tags/dependencies/responses，不改 admin 路由器本身，
# 这样它还能原样给别的项目用。
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(dependencies.get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)
app.include_router(parent_router, prefix="/combined")

# 同一个路由器可用不同前缀挂多次，例如同时暴露 v1 与 latest 两套路径。
app.include_router(users.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/latest")


@app.get("/")
async def root():
    """主应用自己也能直接声明路径操作，和路由器里的并存。"""
    return {"message": "Hello Bigger Applications!"}
