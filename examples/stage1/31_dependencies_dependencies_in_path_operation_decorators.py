"""清单 阶段1 31-dependencies-dependencies-in-path-operation-decorators：装饰器中的依赖。
运行：.venv-learning/bin/python examples/stage1/31_dependencies_dependencies_in_path_operation_decorators.py
"""
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

app = FastAPI(title="decorator-dependencies demo")


# 只做校验、不需要返回值的依赖：适合放在装饰器 dependencies 列表里
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")


def verify_key(x_key: Annotated[str | None, Header()] = None):
    if x_key != "secret-key":
        raise HTTPException(status_code=403, detail="X-Key header invalid")


# 装饰器里声明：接口函数签名保持干净，不用接收用不上的参数
@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
def list_items():
    return [{"name": "item-1"}]


# 对照：需要返回值时仍写在参数里（28 节方式）
@app.get("/items-with-user")
def items_with_user(token: Annotated[str | None, Header()] = None):
    return {"token_seen": token is not None}


# 路由器级：同一组接口共享校验，逐个接口不用重复声明（32 节再讲全局）
router = APIRouter(prefix="/admin", dependencies=[Depends(verify_token)])


@router.get("/stats")
def stats():
    return {"users": 2}


@router.get("/logs")
def logs():
    return {"logs": []}


app.include_router(router)


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/items/")
    print("GET /items/ 无头 ->", r.status_code, r.json())
    assert r.status_code == 403

    r = client.get("/items/", headers={"X-Token": "secret-token"})
    print("GET /items/ 只有 token ->", r.status_code, r.json())
    assert r.status_code == 403  # 还缺 X-Key，第二个依赖拦下

    r = client.get("/items/", headers={"X-Token": "secret-token",
                                       "X-Key": "secret-key"})
    print("GET /items/ 双头齐全 ->", r.status_code, r.json())
    assert r.status_code == 200

    # 路由器级依赖对组内接口都生效
    assert client.get("/admin/stats").status_code == 403
    r = client.get("/admin/stats", headers={"X-Token": "secret-token"})
    print("GET /admin/stats 带 token ->", r.status_code, r.json())
    assert r.status_code == 200
    r = client.get("/admin/logs", headers={"X-Token": "secret-token"})
    print("GET /admin/logs 带 token ->", r.status_code, r.json())
    assert r.status_code == 200
    print("OK 31-dependencies-dependencies-in-path-operation-decorators")
