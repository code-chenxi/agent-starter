"""清单 阶段1 32-dependencies-global-dependencies：全局依赖（应用级 / 路由器级）。
运行：.venv-learning/bin/python examples/stage1/32_dependencies_global_dependencies.py
"""
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient


# 全局依赖：每个请求先过它，适合统一鉴权、请求日志、租户解析
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")


def verify_key(x_key: Annotated[str | None, Header()] = None):
    if x_key != "secret-key":
        raise HTTPException(status_code=403, detail="X-Key header invalid")


# 应用级全局依赖：FastAPI(dependencies=[...])，所有接口都受它管
app = FastAPI(title="global-dependencies demo",
              dependencies=[Depends(verify_token)])


@app.get("/items/")
def list_items():
    return [{"name": "item-1"}]


@app.get("/users/")
def list_users():
    return [{"name": "ada"}]


# 路由器级依赖：在全局之上再加一层，只管组内接口
admin_router = APIRouter(prefix="/admin", dependencies=[Depends(verify_key)])


@admin_router.get("/stats")
def stats():
    return {"users": 2}


app.include_router(admin_router)


if __name__ == "__main__":
    client = TestClient(app)
    # 全局依赖对所有接口生效，包括没单独声明的
    assert client.get("/items/").status_code == 403
    assert client.get("/users/").status_code == 403
    print("无 token 时 /items/ 与 /users/ 都被全局依赖拦下 -> 403")

    headers = {"X-Token": "secret-token"}
    print("GET /items/ 带 token ->",
          client.get("/items/", headers=headers).status_code)
    assert client.get("/items/", headers=headers).status_code == 200

    # admin 还要过路由器级的 verify_key：只有 token 不够
    r = client.get("/admin/stats", headers=headers)
    print("GET /admin/stats 只有 token ->", r.status_code, r.json())
    assert r.status_code == 403
    r = client.get("/admin/stats",
                   headers={**headers, "X-Key": "secret-key"})
    print("GET /admin/stats 双头齐全 ->", r.status_code, r.json())
    assert r.status_code == 200
    print("OK 32-dependencies-global-dependencies")
