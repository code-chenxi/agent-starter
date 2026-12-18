"""清单 阶段1 28-dependencies：依赖注入入门（公共参数 / 鉴权依赖 / 复用）。
运行：.venv-learning/bin/python examples/stage1/28_dependencies.py
"""
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.testclient import TestClient

app = FastAPI(title="dependencies demo")

ITEMS = [{"name": f"item-{i}"} for i in range(10)]


# 依赖就是一个普通函数：参数照样能声明 Query/Header 等，返回值注入接口
def common_params(q: str | None = None,
                  skip: int = Query(0, ge=0),
                  limit: int = Query(5, ge=1, le=50)) -> dict:
    return {"q": q, "skip": skip, "limit": limit}


# 用 Annotated 别名复用声明，多个接口共用同一套分页参数
Commons = Annotated[dict, Depends(common_params)]


@app.get("/items/")
def list_items(commons: Commons):
    result = ITEMS[commons["skip"]: commons["skip"] + commons["limit"]]
    return {"q": commons["q"], "items": result}


@app.get("/users/")
def list_users(commons: Commons):
    # 同一依赖复用到另一个接口，参数定义只写一遍
    return {"q": commons["q"], "skip": commons["skip"],
            "limit": commons["limit"], "users": ["ada", "lin"]}


# 鉴权依赖：校验失败直接抛 HTTPException，接口函数根本不会执行
def verify_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != "secret-token":
        raise HTTPException(status_code=401, detail="invalid token")
    return x_token


@app.get("/private/items/")
def private_items(token: Annotated[str, Depends(verify_token)],
                  commons: Commons):
    return {"token_ok": True, "limit": commons["limit"]}


# 依赖可以是 async 函数，内部能 await 查库/调服务
async def get_settings() -> dict:
    return {"model": "mock", "max_tokens": 512}


@app.get("/settings")
async def settings(cfg: Annotated[dict, Depends(get_settings)]):
    return cfg


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/items/?skip=2&limit=3")
    print("GET /items/?skip=2&limit=3 ->", r.json())
    assert [i["name"] for i in r.json()["items"]] == ["item-2", "item-3", "item-4"]

    # 依赖里的校验同样生效
    r = client.get("/items/?limit=999")
    print("GET /items/?limit=999 ->", r.status_code)
    assert r.status_code == 422

    r = client.get("/users/?q=ada")
    print("GET /users/?q=ada ->", r.json())
    assert r.json()["q"] == "ada"

    # 无 token 被依赖拦下，接口函数不执行
    r = client.get("/private/items/")
    print("GET /private/items/ 无 token ->", r.status_code, r.json())
    assert r.status_code == 401
    r = client.get("/private/items/", headers={"X-Token": "secret-token"})
    print("GET /private/items/ 带 token ->", r.status_code, r.json())
    assert r.status_code == 200

    print("GET /settings ->", client.get("/settings").json())
    print("OK 28-dependencies")
