# WebSockets 长连接

清单：[阶段2 20-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/websockets/（MIT 许可）

## 本节目标

- 能说清 accept、close(code)、WebSocketDisconnect 各在何时用
- 能独立写出带广播和断开清理的聊天室端点
- 能判断本项目流式输出该用 SSE 还是 WebSocket，并说出理由

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **用 `@app.websocket("/ws/...")` 定义，参数同样支持路径/查询/依赖注入**。
- **进函数先 `await ws.accept()`**，没 accept 就收发会直接报错；拒绝连接则 `await ws.close(code=...)` 后 return。
- 收：`receive_text()` / `receive_json()` / `receive_bytes()`；发：对应的 `send_*`，全是 await。
- **客户端断开时 `receive_*` 抛 `WebSocketDisconnect`**，必须捕获并清理连接登记表，否则广播时往死连接上发。
- 广播/聊天室靠自己维护连接集合（示例里的 `clients: set`），框架不帮你管房间。
- 鉴权通常在 accept 前查 query 里的 token 或 Cookie，因为浏览器 WebSocket 不能自定义请求头。

</details>

## 最小示例

```python
@app.websocket("/ws/{room}")
async def chat(ws: WebSocket, room: str):
    await ws.accept()
    try:
        while True:
            msg = await ws.receive_text()
            await ws.send_json({"echo": msg})
    except WebSocketDisconnect:
        pass
```

## 项目对照（agent-starter）

本项目 `app.py` 现在是 HTTP `/agent` 一问一答。以后做 Agent 流式输出有两条路：SSE（阶段1 44）适合服务器单向推 token；WebSocket 适合还要中途发「停止生成/插话」的双向场景。先想清楚要不要双向，别默认上 WebSocket——连接管理、断线重连、心跳都是额外成本。

## 一问一答（自测题）

**问**：为什么 accept 之前不能 send？
2. 广播时某个连接已断开但没从集合移除，会发生什么？
3. 浏览器端 WebSocket 鉴权为什么常把 token 放 query？

<details><summary>看答案</summary>
1. 握手还没完成，协议上连接未建立，发送没有通道。
2. 对死连接 send 抛异常，可能中断整轮广播；所以断开时要 discard，广播也要容错。
3. 浏览器 `WebSocket` API 不允许设置 Authorization 等自定义头，只能走 query/Cookie（注意 token 进日志的风险）。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

HTTP 是一问一答就断，**WebSocket 是握手后保持长连接、双方随时互发消息**。
