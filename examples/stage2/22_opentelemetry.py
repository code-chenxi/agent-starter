"""阶段2 22-opentelemetry：本地模拟 trace 传播（未真连任何 collector）。

本机只装了 opentelemetry-api、没有 sdk/exporter，所以这里用手动 span
字典演示 trace_id 贯穿一次请求；真实接入步骤打印在最后，未真连。
运行：.venv-learning/bin/python examples/stage2/22_opentelemetry.py
"""
import secrets
import time

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI()
spans: list[dict] = []  # 模拟 exporter 收到的 span


@app.middleware("http")
async def trace_middleware(request: Request, call_next):
    trace_id = request.headers.get("traceparent", "").split("-")[1:2] or [secrets.token_hex(16)]
    start = time.perf_counter()
    response = await call_next(request)
    spans.append({
        "name": f"{request.method} {request.url.path}",
        "trace_id": trace_id[0],
        "status": response.status_code,
        "ms": round((time.perf_counter() - start) * 1000, 2),
    })
    response.headers["x-trace-id"] = trace_id[0]
    return response


@app.get("/agent")
def agent():
    return {"reply": "ok"}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/agent", headers={"traceparent": "00-" + "a" * 32 + "-" + "b" * 16 + "-01"})
    print("响应 trace id:", r.headers["x-trace-id"])
    print("收集到的 span:", spans)
    print("真实接入（未真连）：pip install opentelemetry-distro opentelemetry-exporter-otlp")
    print("再用 opentelemetry-instrument 启动，或 FastAPIInstrumentor().instrument_app(app)")
