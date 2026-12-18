"""阶段2 16：中间件进阶——计时 + GZip。"""
import time
from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.testclient import TestClient

app = FastAPI()
ORDER = []

@app.middleware("http")
async def timer(request: Request, call_next):
    ORDER.append("timer-in")
    start = time.perf_counter()
    resp = await call_next(request)
    resp.headers["X-Process-Time"] = f"{time.perf_counter()-start:.4f}"
    ORDER.append("timer-out")
    return resp

app.add_middleware(GZipMiddleware, minimum_size=100)

@app.get("/big")
def big():
    return {"data": "x" * 500}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.get("/big", headers={"accept-encoding": "gzip"})
    assert r.status_code == 200 and len(r.json()["data"]) == 500
    assert "x-process-time" in r.headers
    assert ORDER == ["timer-in", "timer-out"]
    print("16-middleware OK")
