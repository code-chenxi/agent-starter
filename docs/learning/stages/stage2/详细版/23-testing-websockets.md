# 测试 WebSockets

清单：[阶段2 23-testing-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-websockets/（MIT 许可）

## 本节目标

- 能写回声往返、拒绝连接、多连接广播三类测试
- 知道 receive 阻塞的后果及防挂死手段
- 能列出本项目流式通道上线前要测的四种情况

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 基本形：`with client.websocket_connect("/ws/echo") as ws: ws.send_text(...); assert ws.receive_text() == ...`。
- 收发方法与服务端对应：`send_text/receive_text`、`send_json/receive_json`、`send_bytes/receive_bytes`。
- **测拒绝连接**：服务端 close 后客户端 receive 会抛 `WebSocketDisconnect`，断言它的 `code`（示例用 4401 测未授权）。
- 多连接测试（广播）就嵌套开两个 `websocket_connect`，注意 receive 是阻塞的，顺序要设计好防卡死。
- 查询参数、Cookie、请求头在 connect 时传：`websocket_connect(url, headers={...})`。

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

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
with client.websocket_connect(&quot;/ws/echo?token=let-me-in&quot;) as ws:<br>
&nbsp;&nbsp;&nbsp;&nbsp;ws.send_text(&quot;ping&quot;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;assert ws.<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">receive</span>_text() == &quot;echo:ping&quot;
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">测拒绝连接</b>：服务端 close 后客户端 receive 会抛 `WebSocketDisconnect`，断言它的 `code`（示例用 4401 测未授权）。</span></div>
</div>
</div>

## 一问一答

**问**：服务端拒绝连接时，测试里怎么断言？
2. 广播测试里 receive 顺序设计不好会怎样？
3. 为什么这类测试不需要真起 uvicorn？

<details><summary>看答案</summary>
1. 捕获 `WebSocketDisconnect` 并断言 `e.code` 等于约定的关闭码。
2. receive 阻塞等待，消息没来就一直卡，测试超时挂死。
3. TestClient 直接在进程内驱动 ASGI 应用，含 WebSocket 协议模拟。
</details>

## 项目对照（agent-starter）

以后 `/agent` 若加 WebSocket 流式通道，测试就照这个写：连上发一句、断言收到 token 序列、发停止指令断言关闭码；鉴权失败断言 4401。示例已包含回声往返+未授权拒绝两条，可直接 pytest 跑。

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
