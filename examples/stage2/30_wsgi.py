"""阶段2 30-wsgi：在 FastAPI 里挂旧 WSGI 应用（本地模拟，未装 a2wsgi）。

官方做法：from a2wsgi import WSGIMiddleware; app.mount("/old", WSGIMiddleware(flask_app))
本机未装 a2wsgi，这里手写最小 WSGI callable 并直接调用它演示协议本身，
没有真挂载、没有真跑 Flask/Django。
运行：.venv-learning/bin/python examples/stage2/30_wsgi.py
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()


@app.get("/new")
def new():
    return {"from": "fastapi (ASGI)"}


def legacy_wsgi(environ, start_response):
    """WSGI 协议：environ 字典进，start_response + 字节迭代器出。同步阻塞。"""
    body = f"legacy path={environ['PATH_INFO']}".encode()
    start_response("200 OK", [("Content-Type", "text/plain"),
                              ("Content-Length", str(len(body)))])
    return [body]


if __name__ == "__main__":
    print("ASGI 侧:", TestClient(app).get("/new").json())
    captured = {}
    out = legacy_wsgi({"PATH_INFO": "/old/hello"},
                      lambda status, headers: captured.update(status=status))
    print("WSGI 侧（直接调用模拟）:", captured["status"], b"".join(out).decode())
    print("真挂载需 pip install a2wsgi 后 app.mount('/old', WSGIMiddleware(legacy_wsgi))")
