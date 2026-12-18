# 测试 WebSockets（清单 阶段2 23-testing-websockets）

官方：https://fastapi.tiangolo.com/advanced/testing-websockets/
示例：`examples/stage2/23_testing_websockets.py`

## 一句话
**`client.websocket_connect(url)` 当上下文管理器用，在里面 send/receive 做断言，和测 HTTP 一样不开真端口。**

## 要点
- 基本形：`with client.websocket_connect("/ws/echo") as ws: ws.send_text(...); assert ws.receive_text() == ...`。
- 收发方法与服务端对应：`send_text/receive_text`、`send_json/receive_json`、`send_bytes/receive_bytes`。
- **测拒绝连接**：服务端 close 后客户端 receive 会抛 `WebSocketDisconnect`，断言它的 `code`（示例用 4401 测未授权）。
- 多连接测试（广播）就嵌套开两个 `websocket_connect`，注意 receive 是阻塞的，顺序要设计好防卡死。
- 查询参数、Cookie、请求头在 connect 时传：`websocket_connect(url, headers={...})`。

## 和本项目对照
以后 `/agent` 若加 WebSocket 流式通道，测试就照这个写：连上发一句、断言收到 token 序列、发停止指令断言关闭码；鉴权失败断言 4401。示例已包含回声往返+未授权拒绝两条，可直接 pytest 跑。

## 最小骨架
```python
with client.websocket_connect("/ws/echo?token=let-me-in") as ws:
    ws.send_text("ping")
    assert ws.receive_text() == "echo:ping"
```

## 易错提醒
- receive 是阻塞的：顺序错位时测试不是失败而是挂死，给 pytest 加超时把挂死变失败。
- 服务端若先发 welcome/心跳，测试要先消费掉，否则后续断言整体错位。
- 测试能带自定义头、浏览器不能，鉴权测试方式要贴近真实客户端。

## 自测
1. 服务端拒绝连接时，测试里怎么断言？
2. 广播测试里 receive 顺序设计不好会怎样？
3. 为什么这类测试不需要真起 uvicorn？

<details><summary>答案</summary>

1. 捕获 `WebSocketDisconnect` 并断言 `e.code` 等于约定的关闭码。
2. receive 阻塞等待，消息没来就一直卡，测试超时挂死。
3. TestClient 直接在进程内驱动 ASGI 应用，含 WebSocket 协议模拟。

</details>
