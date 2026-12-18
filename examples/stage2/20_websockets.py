"""阶段2 20-websockets：回声 + 广播的最小聊天室（TestClient 本地验证）。

运行：.venv-learning/bin/python examples/stage2/20_websockets.py
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.testclient import TestClient

app = FastAPI()
clients: set[WebSocket] = set()


@app.websocket("/ws/{room}")
async def chat(ws: WebSocket, room: str, name: str = "anon"):
    await ws.accept()  # 握手后必须先 accept 才能收发
    clients.add(ws)
    try:
        await ws.send_json({"type": "welcome", "room": room, "name": name})
        while True:
            msg = await ws.receive_text()  # 阻塞等下一条，断开时抛 WebSocketDisconnect
            for peer in list(clients):
                await peer.send_json({"type": "msg", "from": name, "text": msg})
    except WebSocketDisconnect:
        clients.discard(ws)


if __name__ == "__main__":
    client = TestClient(app)
    with client.websocket_connect("/ws/lobby?name=chenxi") as a:
        print("A 收到:", a.receive_json())
        with client.websocket_connect("/ws/lobby?name=bot") as b:
            print("B 收到:", b.receive_json())
            a.send_text("你好")
            print("A 广播:", a.receive_json())
            print("B 广播:", b.receive_json())
    print("剩余连接数:", len(clients))
