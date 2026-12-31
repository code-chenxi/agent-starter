# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/10-advanced-dependencies/main.py
"""阶段 2 / 10-advanced-dependencies：高级依赖。

三件事：用可调用类实例做带参数的依赖、用 max_concurrency 给依赖限流、
分清 yield 依赖三种 scope 的退出时机。文档里的数据库会话例子依赖
SQLModel，这里用一个假会话类等价演示，不引入新依赖。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/10-advanced-dependencies/main.py`
"""

import time
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse

app = FastAPI()


# ---------- 参数化的依赖：可调用的实例 ----------


# 普通依赖是固定函数；想让依赖“带配置”，就写一个类：
# 配置在 __init__ 里由我们自己传，请求参数在 __call__ 里由 FastAPI 解析。
class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        # 这一步 FastAPI 不管，是我们实例化时自己塞进去的固定内容。
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        # 实例被当函数调用时走这里；q 会被当成查询参数解析并进文档。
        # 返回值就是依赖的值，会传给路径操作函数的参数。
        if q:
            return self.fixed_content in q
        return False


# 造两个配置不同的实例，同一套逻辑复用两次，不用写两个函数。
checker = FixedContentQueryChecker("bar")
foo_checker = FixedContentQueryChecker("foo")


# 注意 Depends 里放的是实例 checker，不是类本身；
# 解析时 FastAPI 相当于调用 checker(q="...")。
@app.get("/query-checker/")
async def read_query_check(
    fixed_content_included: Annotated[bool, Depends(checker)],
):
    return {"fixed_content_in_query": fixed_content_included}


# 换个实例就是换个固定内容，路由和参数形状完全一样。
@app.get("/query-checker-foo/")
async def read_query_check_foo(
    fixed_content_included: Annotated[bool, Depends(foo_checker)],
):
    return {"fixed_content_in_query": fixed_content_included}


# ---------- 限制依赖并发数：max_concurrency ----------


# 假装这是数据库会话：真实项目里这里是 SQLModel/SQLAlchemy 的 Session。
class FakeSession:
    def __init__(self):
        self.closed = False

    def get(self, user_id: int):
        # 假装按 id 查用户，查不到返回 None。
        return {"id": user_id} if user_id == 1 else None

    def close(self):
        self.closed = True


def get_session():
    # yield 依赖：yield 前是“打开”，yield 后是“关闭”，
    # 关闭时机由 scope 决定（见下面三种 scope 的演示）。
    session = FakeSession()
    try:
        yield session
    finally:
        session.close()


# 关键点：把 Depends 对象写进 Annotated 别名，所有路由复用同一个对象，
# 这样它们共享同一份“最多 5 个并发”的额度；
# 若每个路由各写一份 Depends(get_session, max_concurrency=5)，
# 每个路由会有自己独立的 5 个名额，互不影响。
# max_concurrency 必须是正整数，默认 None 表示不限；
# 超额的请求会排队等待，等待期间不占用工作线程。
# 另外每个工作进程、每个事件循环各算一份额度，多进程部署时要乘上进程数。
SessionDep = Annotated[FakeSession, Depends(get_session, max_concurrency=5)]


@app.get("/sessions/first")
def read_with_first_session(session: SessionDep):
    return {"session_closed": session.closed, "via": "first"}


# 第二条路由用同一个别名，和上面共享那 5 个名额。
@app.get("/sessions/second")
def read_with_second_session(session: SessionDep):
    return {"session_closed": session.closed, "via": "second"}


# 注意两个坑：
# 1. 同一请求里复用缓存的依赖值不会重复占名额，只有真正调用的那次占。
# 2. 一个请求若先后要两个受限资源、且第一个要等请求结束才释放，
#    可能自己等自己死锁；需要多个资源时按固定顺序获取。


# ---------- yield 依赖的 scope：退出代码何时跑 ----------


def make_resource(name: str):
    # 工厂函数生成一个 yield 依赖，方便下面三种 scope 共用同一套逻辑。
    def dependency():
        print(f"{name}: 打开")
        try:
            yield name
        finally:
            print(f"{name}: 关闭")

    return dependency


# scope="function"：路径操作函数一结束、响应还没发出去，退出代码就先跑。
# 适合“只在函数里用、用完立刻释放”的资源。
FunctionScopeDep = Annotated[
    str, Depends(make_resource("function-scope"), scope="function")
]

# scope="request"（默认值）：等响应全部发完才跑退出代码。
# 流式响应还在发数据时资源仍可用，代价是占用时间更长。
RequestScopeDep = Annotated[
    str, Depends(make_resource("request-scope"), scope="request")
]

# scope="lifespan"：应用启动时创建一次、所有请求共享，关停时才清理。
# 适合连接池这类全局资源；要限并发就限“每请求取会话”的那个依赖，
# 不要限这个 lifespan 依赖本身。
LifespanScopeDep = Annotated[
    str, Depends(make_resource("lifespan-scope"), scope="lifespan")
]


@app.get("/scopes/function")
def read_function_scope(resource: FunctionScopeDep):
    return {"resource": resource, "exit": "函数结束、响应发送前"}


@app.get("/scopes/request")
def read_request_scope(resource: RequestScopeDep):
    return {"resource": resource, "exit": "响应发送后"}


@app.get("/scopes/lifespan")
def read_lifespan_scope(resource: LifespanScopeDep):
    return {"resource": resource, "exit": "应用关停时"}


# ---------- 流式响应 + yield 依赖：提前释放 ----------


def get_user(user_id: int, session: Annotated[FakeSession, Depends(get_session)]):
    # 子依赖先拿到会话，再用它校验用户；校验不过直接抛 403。
    user = session.get(user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Not authorized")
    # 流式生成过程并不用这个会话，没必要等响应发完才关：
    # 显式 close() 先把连接还回去，yield 后的清理再跑一次也无妨。
    session.close()
    return user


def generate_stream(query: str):
    # 逐字吐出、每字停 0.1 秒，模拟一个发送很慢的流式响应。
    for ch in query:
        yield ch
        time.sleep(0.1)


# dependencies=[...] 里的依赖只负责校验、不把返回值传给函数。
# 试：/generate?user_id=1&query=hello 能流式返回，user_id=2 则 403。
@app.get("/generate", dependencies=[Depends(get_user)])
def generate(query: str):
    return StreamingResponse(content=generate_stream(query))
