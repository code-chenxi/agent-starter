# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/30-dependencies-sub-dependencies/main.py
"""阶段 1-30：子依赖。

依赖自己也可以再依赖别的依赖，形成一棵树，
框架会从叶子往上逐层解析，把每层返回值注入上一层。
同一请求里同一个依赖默认只执行一次，结果缓存后多处复用；
确实需要每次都重新执行时，用 use_cache=False 关掉缓存。
"""

from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()


# 第一层（叶子）依赖：只负责把查询参数 q 拎出来。
def query_extractor(q: str | None = None):
    return q


# 第二层依赖：它既是依赖、又依赖别人。
# q 来自子依赖 query_extractor 的返回值，
# last_query 是自己声明的 cookie，没传 q 时拿 cookie 里的旧值兜底。
def query_or_cookie_extractor(
    q: Annotated[str | None, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q


# 接口只声明最外层依赖，框架会先跑 query_extractor 再跑这一层。
@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str | None, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}


# --- 缓存演示：用计数器观察同一依赖到底执行了几次 ---
call_counter = {"count": 0}


def get_value():
    # 每真正执行一次就加一，返回值即当前计数。
    call_counter["count"] += 1
    return f"value-{call_counter['count']}"


async def needy_dependency(
    # use_cache=False：哪怕本请求里已经算过，也要再实际调用一次。
    fresh_value: Annotated[str, Depends(get_value, use_cache=False)],
):
    return {"fresh_value": fresh_value}


@app.get("/needy/")
async def read_needy(result: Annotated[dict, Depends(needy_dependency)]):
    return result


# 同一接口里三处用到 get_value：前两处走缓存拿到同一个值，
# 第三处关了缓存，会再执行一次拿到新值。
@app.get("/cache-demo/")
async def read_cache_demo(
    first: Annotated[str, Depends(get_value)],
    second: Annotated[str, Depends(get_value)],
    fresh: Annotated[str, Depends(get_value, use_cache=False)],
):
    return {"first": first, "second": second, "fresh": fresh}
