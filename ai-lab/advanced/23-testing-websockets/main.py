# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/23-testing-websockets/main.py
"""阶段 2 / 23-testing-websockets：用 TestClient 测 WebSocket。

不用起真实服务器：同一个 TestClient 既能发普通 HTTP 请求，
也能用 websocket_connect 连上 WebSocket 端点收发消息。
被测 app 和测试函数都写在本文件里，test_ 开头的函数可被 pytest 收集
（在 ai-lab 目录执行 `uv run pytest advanced/23-testing-websockets/main.py`，
需要环境里装有 pytest；也可以直接 import 后手动调用这些函数）。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/23-testing-websockets/main.py`
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket

app = FastAPI()


@app.get("/")
async def read_main():
    # 普通 HTTP 接口，拿来和 WebSocket 测试做对照。
    return {"msg": "Hello World"}


@app.websocket("/ws")
async def websocket(websocket: WebSocket):
    # 连上后主动推一条 JSON，然后主动关闭，方便测试一次性断言。
    await websocket.accept()
    await websocket.send_json({"msg": "Hello WebSocket"})
    await websocket.close()


@app.websocket("/ws-echo")
async def websocket_echo(websocket: WebSocket):
    # 回声版：客户端发文本，服务端原样回文本，用来演示 send/receive 配对。
    await websocket.accept()
    data = await websocket.receive_text()
    await websocket.send_text(f"Message text was: {data}")
    await websocket.close()


def test_read_main():
    # HTTP 测试和平时一样：建 client、发请求、断言状态码和响应体。
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}


def test_websocket():
    client = TestClient(app)
    # websocket_connect 要放在 with 里：进入时建连，退出时断开。
    with client.websocket_connect("/ws") as websocket:
        # receive_json 等服务端推来的那条 JSON 并解析成 dict。
        data = websocket.receive_json()
        assert data == {"msg": "Hello WebSocket"}


def test_websocket_echo():
    client = TestClient(app)
    with client.websocket_connect("/ws-echo") as websocket:
        # 先发后收，断言回声内容符合预期。
        websocket.send_text("hello")
        data = websocket.receive_text()
        assert data == "Message text was: hello"
