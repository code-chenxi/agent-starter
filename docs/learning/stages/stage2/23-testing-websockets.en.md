# Testing WebSockets

Learning index: [Advanced User Guide 23-testing-websockets](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/testing-websockets/ (MIT License)

## Objectives for This Section

- Be able to use TestClient's websocket_connect to connect to an endpoint for testing
- Be able to send_text in the connection and assert the receive_text reply
- Know that WebSocket testing only needs TestClient, with no need to start a real server

You can use the same `TestClient` to test WebSockets.

To do this, use `TestClient` in a `with` statement to connect to the WebSocket:

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket

app = FastAPI()

@app.get("/")
async def read_main():
    return {"msg": "Hello World"}

@app.websocket("/ws")
async def websocket(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_json({"msg": "Hello WebSocket"})
    await websocket.close()

def test_read_main():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}

def test_websocket():
    client = TestClient(app)
    with client.websocket_connect("/ws") as websocket:
        data = websocket.receive_json()
        assert data == {"msg": "Hello WebSocket"}
```

> **Note: Note**
>
>
> For more details, check Starlette's documentation: [Testing WebSockets](https://starlette.dev/testclient/#testing-websocket-sessions).
