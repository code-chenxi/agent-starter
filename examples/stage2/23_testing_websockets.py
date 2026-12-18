"""阶段2 23-testing-websockets：用 websocket_connect 测收发与断开码。

运行：.venv-learning/bin/python examples/stage2/23_testing_websockets.py
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketState

app = FastAPI()


@app.websocket("/ws/echo")
async def echo(ws: WebSocket, token: str = ""):
    if token != "let-me-in":
        await ws.close(code=4401)  # 自定义关闭码：未授权（4000-4999 私有段）
        return
    await ws.accept()
    try:
        while True:
            text = await ws.receive_text()
            if text == "bye":
                await ws.send_text("再见")
                await ws.close(code=1000)
                return
            await ws.send_text(f"echo:{text}")
    except WebSocketDisconnect:
        pass


def test_echo_roundtrip():
    client = TestClient(app)
    with client.websocket_connect("/ws/echo?token=let-me-in") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "echo:ping"
        ws.send_text("bye")
        assert ws.receive_text() == "再见"


def test_bad_token_rejected():
    client = TestClient(app)
    try:
        with client.websocket_connect("/ws/echo?token=wrong") as ws:
            ws.receive_text()
        raise AssertionError("应当被拒绝")
    except WebSocketDisconnect as e:
        assert e.code == 4401, e.code


if __name__ == "__main__":
    test_echo_roundtrip()
    test_bad_token_rejected()
    print("websocket 测试 2 条通过（也可 pytest 本文件）")
