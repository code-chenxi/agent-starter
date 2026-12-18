"""清单 阶段1 29-dependencies-classes-as-dependencies：类作为依赖。
运行：.venv-learning/bin/python examples/stage1/29_dependencies_classes_as_dependencies.py
"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.testclient import TestClient

app = FastAPI(title="class-dependencies demo")


# 方式一：类本身作依赖，__init__ 参数就是依赖参数，注入的是实例
class Pagination:
    def __init__(self, skip: int = Query(0, ge=0),
                 limit: int = Query(5, ge=1, le=50)):
        self.skip = skip
        self.limit = limit


@app.get("/items/")
def list_items(page: Annotated[Pagination, Depends(Pagination)]):
    return {"skip": page.skip, "limit": page.limit,
            "items": [f"item-{i}" for i in range(page.skip, page.skip + page.limit)]}


# 简写：Annotated[Pagination, Depends()] 可省略类名，FastAPI 用类型推断
@app.get("/users/")
def list_users(page: Annotated[Pagination, Depends()]):
    return {"skip": page.skip, "limit": page.limit, "users": ["ada"]}


# 方式二：可调用类实例作依赖，构造时带配置，__call__ 处理每次请求
class RateLimiter:
    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.calls = 0

    def __call__(self, request: Request):
        self.calls += 1
        if self.calls > self.max_calls:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        return self.calls


limiter = RateLimiter(max_calls=2)


@app.get("/limited")
def limited(calls: Annotated[int, Depends(limiter)]):
    return {"calls": calls}


# 固定内容查询类：构造参数在声明处给定，类似官方 FixedContentQuery 的思路
class FixedContentQuery:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        return q == self.fixed_content


checker = FixedContentQuery("open-sesame")


@app.get("/gate")
def gate(ok: Annotated[bool, Depends(checker)]):
    return {"open": ok}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/items/?skip=1&limit=2")
    print("GET /items/?skip=1&limit=2 ->", r.json())
    assert r.json()["items"] == ["item-1", "item-2"]

    r = client.get("/users/")
    print("GET /users/ ->", r.json())
    assert r.json() == {"skip": 0, "limit": 5, "users": ["ada"]}

    # 限流器实例跨请求保持状态：第 3 次被拦
    print("GET /limited x1 ->", client.get("/limited").json())
    print("GET /limited x2 ->", client.get("/limited").json())
    r = client.get("/limited")
    print("GET /limited x3 ->", r.status_code, r.json())
    assert r.status_code == 429

    print("GET /gate?q=open-sesame ->",
          client.get("/gate?q=open-sesame").json())
    print("GET /gate?q=nope ->", client.get("/gate?q=nope").json())
    assert client.get("/gate?q=open-sesame").json() == {"open": True}
    print("OK 29-dependencies-classes-as-dependencies")
