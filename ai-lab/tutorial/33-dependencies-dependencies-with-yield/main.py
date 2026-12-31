# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/33-dependencies-dependencies-with-yield/main.py
"""阶段 1-33：yield 依赖。

需要“用完要收尾”的资源（数据库会话、连接、客户端）适合 yield 依赖：
yield 之前是准备阶段，yield 出的值注入接口，
yield 之后是清理阶段，默认在响应发出后执行。
每个依赖里只用一次 yield，清理代码放 finally 保证异常时也执行。
"""

from contextlib import asynccontextmanager, contextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()


# 假的数据库会话：只有打开/关闭两个动作，方便观察生命周期。
class DBSession:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


# 最典型的 yield 依赖：建会话 -> 交出去用 -> 最后关掉。
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        # 无论接口正常返回还是抛异常，这里都会执行。
        db.close()


@app.get("/db-demo/")
async def read_db_demo(db: Annotated[DBSession, Depends(get_db)]):
    # 接口拿到的是 yield 出来的那个会话对象，此时还没关闭。
    return {"closed_during_request": db.closed}


# --- 带 yield 的子依赖链：a <- b <- c，退出顺序与进入相反 ---
# 每层清理时还需要下层的值，所以下层必须活得比上层久，
# 框架按上下文管理器的嵌套顺序保证这一点。


class DepA:
    def close(self):
        pass


class DepB:
    def close(self, dep_a: DepA):
        # 关闭自己时还要用 dep_a，说明 dep_a 此时尚未被清理。
        pass


class DepC:
    def close(self, dep_b: DepB):
        pass


def generate_dep_a() -> DepA:
    return DepA()


def generate_dep_b() -> DepB:
    return DepB()


def generate_dep_c() -> DepC:
    return DepC()


async def dependency_a():
    dep_a = generate_dep_a()
    try:
        yield dep_a
    finally:
        dep_a.close()


async def dependency_b(dep_a: Annotated[DepA, Depends(dependency_a)]):
    dep_b = generate_dep_b()
    try:
        yield dep_b
    finally:
        dep_b.close(dep_a)


async def dependency_c(dep_b: Annotated[DepB, Depends(dependency_b)]):
    dep_c = generate_dep_c()
    try:
        yield dep_c
    finally:
        dep_c.close(dep_b)


@app.get("/sub-deps/")
async def read_sub_deps(dep_c: Annotated[DepC, Depends(dependency_c)]):
    # 接口只声明最外层，a、b 两层由框架顺着依赖链先建好。
    return {"dep_c_ready": dep_c is not None}


# --- yield + HTTPException：依赖可以把业务异常翻译成 HTTP 错误 ---
data = {
    "plumbus": {"description": "Freshly pickled plumbus", "owner": "Morty"},
    "portal-gun": {"description": "Gun to create portals", "owner": "Rick"},
}


class OwnerError(Exception):
    pass


def get_username_owner():
    try:
        yield "Rick"
    except OwnerError as e:
        # 接口抛出的 OwnerError 会传回这里，换成 400 再抛出去。
        raise HTTPException(status_code=400, detail=f"Owner error: {e}")


@app.get("/items/{item_id}")
def get_item_owner(item_id: str, username: Annotated[str, Depends(get_username_owner)]):
    if item_id not in data:
        raise HTTPException(status_code=404, detail="Item not found")
    item = data[item_id]
    if item["owner"] != username:
        # 这里抛的不是 HTTP 异常，靠上面的依赖 except 兜底转换。
        raise OwnerError(username)
    return item


# --- 反面例子：except 吞掉异常又不重抛，错误会无声消失 ---
class InternalError(Exception):
    pass


def get_username_swallow():
    try:
        yield "Rick"
    except InternalError:
        # 只打印不 raise：框架察觉不到异常，
        # 客户端拿到 500，服务端日志却没有错误信息。不要这样写。
        print("Oops, we didn't raise again")


@app.get("/swallow/{item_id}")
def get_item_swallow(item_id: str, username: Annotated[str, Depends(get_username_swallow)]):
    if item_id == "portal-gun":
        raise InternalError(f"The portal gun is too dangerous to be owned by {username}")
    if item_id != "plumbus":
        raise HTTPException(status_code=404, detail="Item not found, there's only a plumbus here")
    return item_id


# --- 正确写法：捕获后用裸 raise 把原异常继续抛出去 ---
def get_username_reraise():
    try:
        yield "Rick"
    except InternalError:
        print("We don't swallow the internal error here, we raise again")
        raise


@app.get("/reraise/{item_id}")
def get_item_reraise(item_id: str, username: Annotated[str, Depends(get_username_reraise)]):
    if item_id == "portal-gun":
        raise InternalError(f"The portal gun is too dangerous to be owned by {username}")
    if item_id != "plumbus":
        raise HTTPException(status_code=404, detail="Item not found, there's only a plumbus here")
    return item_id


# --- scope="function"：接口函数一返回就清理，赶在响应发送之前 ---
def get_username_early_exit():
    try:
        yield "Rick"
    finally:
        print("Cleanup before response is sent")


@app.get("/users/me")
def get_user_me(
    username: Annotated[str, Depends(get_username_early_exit, scope="function")],
):
    # scope 三档：function=函数结束清理，request=响应后清理（默认），
    # lifespan=应用启动时建一次、关闭时才清理，请求之间共享。
    return username


# --- 上下文管理器函数直接当依赖：带 @asynccontextmanager 的版本 ---
# 真实场景这里会打开一个 HTTP 客户端（如 httpx 的 AsyncClient）并 yield 它，
# 本文件用假客户端代替，避免示例依赖外网和额外包。


class FakeAsyncClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.closed = False

    async def aclose(self):
        self.closed = True


@asynccontextmanager
async def github_client():
    client = FakeAsyncClient(base_url="https://api.github.com")
    try:
        yield client
    finally:
        await client.aclose()


# scope="lifespan"：启动时开一次、所有请求共用、关停时关闭。
GitHubClient = Annotated[FakeAsyncClient, Depends(github_client, scope="lifespan")]


@app.get("/release")
async def read_release(github: GitHubClient):
    # 文档原例在这里发真实请求取最新 release 的 tag；
    # 假客户端不联网，只回显它指向的地址证明注入成功。
    return {"base_url": github.base_url}


# 同步版上下文管理器同样能当依赖，原理一致。
@contextmanager
def sync_resource():
    resource = {"ready": True}
    try:
        yield resource
    finally:
        resource["ready"] = False


@app.get("/sync-resource/")
def read_sync_resource(resource: Annotated[dict, Depends(sync_resource)]):
    return resource


# --- 在 yield 依赖内部使用上下文管理器类 ---
class MySuperContextManager:
    def __init__(self):
        self.db = DBSession()

    def __enter__(self):
        return self.db

    def __exit__(self, exc_type, exc_value, traceback):
        self.db.close()


async def get_db_with_cm():
    # with 块保证退出时调用 __exit__ 关会话，和 try/finally 等价。
    with MySuperContextManager() as db:
        yield db


@app.get("/db-cm-demo/")
async def read_db_cm_demo(db: Annotated[DBSession, Depends(get_db_with_cm)]):
    return {"closed_during_request": db.closed}
