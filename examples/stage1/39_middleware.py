# 39-middleware：计时头 + 执行顺序（洋葱模型）
import time
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI()
order: list[str] = []


@app.middleware("http")
async def first_added(request: Request, call_next):
    order.append("first-in")
    response = await call_next(request)
    order.append("first-out")
    return response


@app.middleware("http")
async def add_process_time(request: Request, call_next):
    order.append("timer-in")
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}"
    order.append("timer-out")
    return response


@app.get("/ping")
async def ping():
    return {"pong": True}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/ping")
    assert r.status_code == 200 and float(r.headers["X-Process-Time"]) >= 0
    # 后添加的 timer 在外层：先入后出
    assert order == ["timer-in", "first-in", "first-out", "timer-out"], order
    r = client.get("/no-such-path")
    assert r.status_code == 404 and "X-Process-Time" in r.headers
    print("39 OK：计时头存在，顺序为后加先跑，404 也经过中间件")
