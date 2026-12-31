# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/20-websockets/main.py
"""阶段 2 / 20-websockets：WebSocket 长连接。

文档给了三个递进的例子：最简回声聊天、带依赖校验的聊天、
多客户端广播聊天。三个例子原本都占用 "/" 和同名函数，
这里把页面拆到不同路径、函数改名，让它们在同一个 app 里共存：
- "/"            + "/ws"               最简版
- "/chat-deps"   + "/items/{item_id}/ws" 带 Cookie/Query 依赖版
- "/chat-multi"  + "/ws/{client_id}"    多客户端广播版
另外补一个 "/ws-json" 演示 JSON / 二进制收发。

服务端需要 websockets 库才能真正跑 WebSocket 协议，
fastapi[standard] 已经带了它，不用再单独 uv add。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/20-websockets/main.py`
然后浏览器打开 http://127.0.0.1:8000/ （生产环境前端一般是
React/Vue/移动端，这里用一页内嵌 JS 只是为了聚焦服务端写法）。
"""

from typing import Annotated

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Header,
    Query,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
    status,
)
from fastapi.responses import HTMLResponse

app = FastAPI()


# ---------------------------------------------------------------------------
# 例子一：最简回声。页面里用浏览器自带的 WebSocket 对象连 /ws，
# 发什么，服务端就回一句带前缀的同样内容。
# ---------------------------------------------------------------------------

html = """
<!DOCTYPE html>
<html>
    <head><title>Chat</title></head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id="messages"></ul>
        <script>
            var ws = new WebSocket("ws://localhost:8000/ws");
            ws.onmessage = function(event) {
                var li = document.createElement("li");
                li.appendChild(document.createTextNode(event.data));
                document.getElementById("messages").appendChild(li);
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText");
                ws.send(input.value);
                input.value = "";
                event.preventDefault();
            }
        </script>
    </body>
</html>
"""


@app.get("/")
async def get():
    # 普通 GET 路由返回整页 HTML，浏览器打开后 JS 再去连 WebSocket。
    return HTMLResponse(html)


# WebSocket 路由用 @app.websocket 注册，函数参数里放 WebSocket 对象。
# （这个 WebSocket 类其实来自 Starlette，FastAPI 只是转手导出方便导入。）
@app.websocket("/ws")
async def websocket_echo(websocket: WebSocket):
    # 连接进来先 accept() 握手，之后才能收发；不 accept 就等于拒绝。
    await websocket.accept()
    try:
        while True:
            # receive_text() 会一直等到客户端发来一条文本；
            # 客户端断开时这里抛 WebSocketDisconnect。
            # 文档的最简版省略了处理，实际代码应像这样接住它，
            # 否则每次正常断开都会变成一条异常日志（例子三还会做广播清理）。
            data = await websocket.receive_text()
            await websocket.send_text(f"Message text was: {data}")
    except WebSocketDisconnect:
        pass


# 文档顺带提了一句：文本之外还能收发 JSON 和二进制，这里单独演示。
@app.websocket("/ws-json")
async def websocket_json(websocket: WebSocket):
    await websocket.accept()
    # 先主动推一条 JSON 给客户端。
    await websocket.send_json({"msg": "connected"})
    try:
        while True:
            # receive() 拿到原始消息字典，按类型分发处理。
            message = await websocket.receive()
            if message["type"] == "websocket.disconnect":
                break
            if "text" in message:
                await websocket.send_json({"echo_text": message["text"]})
            elif "bytes" in message:
                # 二进制原样回发：send_bytes 对应 receive_bytes。
                await websocket.send_bytes(message["bytes"])
    except WebSocketDisconnect:
        pass


# ---------------------------------------------------------------------------
# 例子二：在 WebSocket 里用依赖和参数。
# Depends / Security / Cookie / Header / Path / Query 都能像普通接口那样用，
# 下面实际用到了 Cookie、Query、Header、Depends，item_id 是路径参数。
# ---------------------------------------------------------------------------

html_with_deps = """
<!DOCTYPE html>
<html>
    <head><title>Chat</title></head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <label>Item ID: <input type="text" id="itemId" autocomplete="off" value="foo"/></label>
            <label>Token: <input type="text" id="token" autocomplete="off" value="some-key-token"/></label>
            <button onclick="connect(event)">Connect</button>
            <hr>
            <label>Message: <input type="text" id="messageText" autocomplete="off"/></label>
            <button>Send</button>
        </form>
        <ul id="messages"></ul>
        <script>
            var ws = null;
            function connect(event) {
                var itemId = document.getElementById("itemId");
                var token = document.getElementById("token");
                // itemId 进路径，token 作为查询参数交给服务端的依赖去校验。
                ws = new WebSocket(
                    "ws://localhost:8000/items/" + itemId.value + "/ws?token=" + token.value
                );
                ws.onmessage = function(event) {
                    var li = document.createElement("li");
                    li.appendChild(document.createTextNode(event.data));
                    document.getElementById("messages").appendChild(li);
                };
                event.preventDefault();
            }
            function sendMessage(event) {
                var input = document.getElementById("messageText");
                ws.send(input.value);
                input.value = "";
                event.preventDefault();
            }
        </script>
    </body>
</html>
"""


@app.get("/chat-deps")
async def get_chat_deps():
    return HTMLResponse(html_with_deps)


# 依赖函数：从 Cookie、查询参数或请求头里任取一个凭证，
# 三处都没有就拒绝连接。注意 WebSocket 场景抛的是 WebSocketException
# 并带关闭码（这里 1008 表示策略违规），而不是 HTTP 的 HTTPException。
async def get_cookie_or_token(
    websocket: WebSocket,
    session: Annotated[str | None, Cookie()] = None,
    token: Annotated[str | None, Query()] = None,
    x_token: Annotated[str | None, Header()] = None,
):
    if session is None and token is None and x_token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return session or token or x_token


@app.websocket("/items/{item_id}/ws")
async def websocket_with_deps(
    *,
    websocket: WebSocket,
    item_id: str,
    q: int | None = None,
    cookie_or_token: Annotated[str, Depends(get_cookie_or_token)],
):
    # 依赖先于函数体执行：校验不过，连接在 accept 之前就被关掉。
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(
                f"Session cookie or query token value is: {cookie_or_token}"
            )
            if q is not None:
                await websocket.send_text(f"Query parameter q is: {q}")
            await websocket.send_text(
                f"Message text was: {data}, for item ID: {item_id}"
            )
    except WebSocketDisconnect:
        pass


# ---------------------------------------------------------------------------
# 例子三：多客户端广播 + 断开处理。
# 用一个管理器记住所有活着的连接，谁发消息就广播给所有人，
# 谁断开就把他从名单里摘掉并通知剩下的人。
# 注意这只是单进程内存方案：多 worker / 多机器时要换 Redis 之类的
# 外部广播通道（例如 encode/broadcaster），名单不能只放本进程列表里。
# ---------------------------------------------------------------------------

html_multi = """
<!DOCTYPE html>
<html>
    <head><title>Chat</title></head>
    <body>
        <h1>WebSocket Chat</h1>
        <h2>Your ID: <span id="ws-id"></span></h2>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id="messages"></ul>
        <script>
            var client_id = Date.now();
            document.querySelector("#ws-id").textContent = client_id;
            var ws = new WebSocket(`ws://localhost:8000/ws/${client_id}`);
            ws.onmessage = function(event) {
                var li = document.createElement("li");
                li.appendChild(document.createTextNode(event.data));
                document.getElementById("messages").appendChild(li);
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText");
                ws.send(input.value);
                input.value = "";
                event.preventDefault();
            }
        </script>
    </body>
</html>
"""


class ConnectionManager:
    """维护当前在线连接的名单，并提供单发 / 广播两个动作。"""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        # 先完成握手，再登记进名单，顺序反了广播可能发给没就绪的连接。
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


@app.get("/chat-multi")
async def get_chat_multi():
    return HTMLResponse(html_multi)


@app.websocket("/ws/{client_id}")
async def websocket_broadcast(websocket: WebSocket, client_id: int):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # 先私下回发送者一句，再广播给所有人（包括发送者自己）。
            await manager.send_personal_message(f"You wrote: {data}", websocket)
            await manager.broadcast(f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        # 客户端关页面 / 断网时 receive_text 抛这个异常，
        # 在这里清理名单并通知其他人，而不是让异常冒泡成报错日志。
        manager.disconnect(websocket)
        await manager.broadcast(f"Client #{client_id} left the chat")
