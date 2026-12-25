# 测试 WebSockets

清单：[阶段2 23-testing-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-websockets/（MIT 许可）

## 本节目标

- 能写回声往返、拒绝连接、多连接广播三类测试
- 知道 receive 阻塞的后果及防挂死手段
- 能列出本项目流式通道上线前要测的四种情况

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

你可以使用同一个 `TestClient` 来测试 WebSockets。

为此，在 `with` 语句中使用 `TestClient` 连接到 WebSocket：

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

> **注意：注意**
>
>
> 更多细节请查看 Starlette 的文档：[测试 WebSockets](https://starlette.dev/testclient/#testing-websocket-sessions)。
>

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**`client.websocket_connect(url)` 当上下文管理器用，在里面 send/receive 做断言，和测 HTTP 一样不开真端口。**

- receive 是阻塞的：顺序错位时测试不是失败而是挂死，给 pytest 加超时把挂死变失败。
- 服务端若先发 welcome/心跳，测试要先消费掉，否则后续断言整体错位。
- 测试能带自定义头、浏览器不能，鉴权测试方式要贴近真实客户端。

## 本章自检

- [ ] 能写回声往返、拒绝连接、多连接广播三类测试
- [ ] 知道 receive 阻塞的后果及防挂死手段
- [ ] 能列出本项目流式通道上线前要测的四种情况
