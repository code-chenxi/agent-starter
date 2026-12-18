"""清单 阶段1 33-dependencies-dependencies-with-yield：yield 依赖（资源释放）。
运行：.venv-learning/bin/python examples/stage1/33_dependencies_dependencies_with_yield.py
"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

app = FastAPI(title="yield-dependencies demo")

# 记录资源生命周期事件，验证释放确实发生
events: list[str] = []


class FakeDB:
    def __init__(self):
        self.closed = False

    def query(self, name: str) -> dict:
        if self.closed:
            raise RuntimeError("connection closed")
        return {"name": name, "from": "fake-db"}

    def close(self):
        self.closed = True


# yield 前是获取资源，yield 的值注入接口，yield 后是释放（响应发出后执行）
def get_db():
    db = FakeDB()
    events.append("db opened")
    try:
        yield db
    finally:
        db.close()
        events.append("db closed")


@app.get("/items/{name}")
def get_item(name: str, db: Annotated[FakeDB, Depends(get_db)]):
    events.append("handler running")
    return db.query(name)


# 异常路径：接口抛错时 finally 仍执行，资源照样释放
@app.get("/boom")
def boom(db: Annotated[FakeDB, Depends(get_db)]):
    events.append("handler boom")
    raise HTTPException(status_code=500, detail="simulated failure")


# 事务型依赖：成功提交、异常回滚（用事件模拟 commit/rollback）
def get_tx():
    events.append("tx begin")
    try:
        yield {"tx": True}
    except Exception:
        events.append("tx rollback")
        raise
    else:
        events.append("tx commit")
    finally:
        events.append("tx end")


@app.post("/tx-ok")
def tx_ok(tx: Annotated[dict, Depends(get_tx)]):
    return {"ok": True}


@app.post("/tx-fail")
def tx_fail(tx: Annotated[dict, Depends(get_tx)]):
    raise HTTPException(status_code=422, detail="bad input")


if __name__ == "__main__":
    client = TestClient(app, raise_server_exceptions=False)

    events.clear()
    r = client.get("/items/ada")
    print("GET /items/ada ->", r.json(), "| events:", events)
    assert events == ["db opened", "handler running", "db closed"]

    events.clear()
    r = client.get("/boom")
    print("GET /boom ->", r.status_code, "| events:", events)
    assert r.status_code == 500
    assert events == ["db opened", "handler boom", "db closed"]

    events.clear()
    r = client.post("/tx-ok")
    print("POST /tx-ok ->", r.json(), "| events:", events)
    assert events == ["tx begin", "tx commit", "tx end"]

    events.clear()
    r = client.post("/tx-fail")
    print("POST /tx-fail ->", r.status_code, "| events:", events)
    assert "tx rollback" in events and events[-1] == "tx end"
    print("OK 33-dependencies-dependencies-with-yield")
