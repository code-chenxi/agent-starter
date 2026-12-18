"""阶段2 34-strict-content-type：无 Content-Type 的请求体默认不按 JSON 解析。

新版 FastAPI 默认 strict_content_type=True（防 CSRF 式跨站表单伪造）；
老客户端不带头时可显式关掉，但要清楚代价。
运行：.venv-learning/bin/python examples/stage2/34_strict_content_type.py
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel


class In(BaseModel):
    text: str


def make_app(strict: bool) -> FastAPI:
    app = FastAPI(strict_content_type=strict)

    @app.post("/agent")
    def agent(body: In):
        return {"echo": body.text}

    return app


if __name__ == "__main__":
    body = '{"text": "hi"}'
    strict = TestClient(make_app(True), raise_server_exceptions=False)
    lax = TestClient(make_app(False), raise_server_exceptions=False)
    print("严格模式 无头:", strict.post("/agent", content=body).status_code)
    print("严格模式 带 json 头:", strict.post(
        "/agent", content=body, headers={"content-type": "application/json"}).status_code)
    print("宽松模式 无头:", lax.post("/agent", content=body).status_code)
