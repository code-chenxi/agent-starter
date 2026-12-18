"""清单 阶段1 30-dependencies-sub-dependencies：子依赖（依赖套依赖）与结果缓存。
运行：.venv-learning/bin/python examples/stage1/30_dependencies_sub_dependencies.py
"""
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

app = FastAPI(title="sub-dependencies demo")

USERS = {"token-ada": {"name": "ada", "role": "admin"},
         "token-lin": {"name": "lin", "role": "user"}}

# 统计 get_db 被调用次数，验证同一请求内依赖只执行一次（缓存）
db_calls = {"count": 0}


def get_db() -> dict:
    db_calls["count"] += 1
    return {"users": USERS, "conn_id": db_calls["count"]}


# 子依赖：get_current_user 自己依赖 get_db 和请求头，链式组装
def get_current_user(
    db: Annotated[dict, Depends(get_db)],
    x_token: Annotated[str | None, Header()] = None,
) -> dict:
    user = db["users"].get(x_token or "")
    if user is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return user


# 再套一层：管理员依赖建立在当前用户之上
def require_admin(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    return user


@app.get("/me")
def me(user: Annotated[dict, Depends(get_current_user)]):
    return user


@app.get("/admin")
def admin(user: Annotated[dict, Depends(require_admin)]):
    return {"hello": user["name"]}


# 同一请求里两处依赖 get_db：默认只执行一次，结果复用
@app.get("/both")
def both(db1: Annotated[dict, Depends(get_db)],
         user: Annotated[dict, Depends(get_current_user)]):
    return {"conn_id": db1["conn_id"], "user": user["name"],
            "db_calls_total": db_calls["count"]}


# use_cache=False：强制每次重新执行（需要新鲜连接/随机值时用）
@app.get("/fresh")
def fresh(a: Annotated[dict, Depends(get_db, use_cache=False)],
          b: Annotated[dict, Depends(get_db, use_cache=False)]):
    return {"a": a["conn_id"], "b": b["conn_id"]}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/me", headers={"X-Token": "token-ada"})
    print("GET /me ada ->", r.json())
    assert r.json() == {"name": "ada", "role": "admin"}

    r = client.get("/me")
    print("GET /me 无 token ->", r.status_code)
    assert r.status_code == 401

    r = client.get("/admin", headers={"X-Token": "token-lin"})
    print("GET /admin lin ->", r.status_code, r.json())
    assert r.status_code == 403  # 已认证但权限不足
    r = client.get("/admin", headers={"X-Token": "token-ada"})
    print("GET /admin ada ->", r.json())
    assert r.status_code == 200

    before = db_calls["count"]
    r = client.get("/both", headers={"X-Token": "token-ada"})
    print("GET /both ->", r.json(), "本次 get_db 执行次数:",
          db_calls["count"] - before)
    assert db_calls["count"] - before == 1  # 两处依赖只执行一次

    r = client.get("/fresh")
    print("GET /fresh (use_cache=False) ->", r.json())
    assert r.json()["a"] != r.json()["b"]
    print("OK 30-dependencies-sub-dependencies")
