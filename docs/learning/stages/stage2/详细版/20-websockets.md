# WebSockets 长连接（清单 阶段2 20-websockets）

官方：https://fastapi.tiangolo.com/advanced/websockets/
示例：`examples/stage2/20_websockets.py`

## 1. 它解决什么问题
HTTP 的模型是请求—响应：客户端不问，服务器不能主动说话。聊天、实时进度、Agent 流式 token 这类「服务器要随时推」的场景，要么轮询（浪费），要么长连接。WebSocket 在一次 HTTP 握手（Upgrade）后把连接升级为全双工通道，之后双方随时互发帧，直到一方关闭。

对照 Spring：相当于 Spring 的 `@ServerEndpoint` / WebSocketHandler；FastAPI 这边就是一个 async 函数加 while 循环，没有单独的 handler 类。

## 2. 定义端点与参数
```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

@app.websocket("/ws/{room}")
async def chat(ws: WebSocket, room: str, name: str = "anon"):
    await ws.accept()
    ...
```
路径参数、查询参数、依赖注入的声明方式和 HTTP 接口一致，校验失败时连接会被关掉（关闭码 1008 一类）。`WebSocket` 对象本身相当于 HTTP 的 `Request`，能拿到 headers、cookies、client 地址。

## 3. accept / close 与关闭码
- `await ws.accept()`：完成握手。**accept 之前不能收发**，这是最常见的第一坑。
- 想拒绝（比如 token 不对）：`await ws.close(code=4401)` 后 return。1000 是正常关闭；4000–4999 是应用私有段，可自定义语义（如 4401 未授权、4403 禁止）。
- 服务端主动结束会话：发完最后一条消息后 `await ws.close(code=1000)`。

## 4. 收发消息
三种形态一一对应：`receive_text/send_text`、`receive_json/send_json`、`receive_bytes/send_bytes`。`receive_*` 会一直等到下一条消息或连接断开——所以端点函数本质是一个 `while True` 循环，每个连接占一个协程。注意：**在循环里做同步阻塞调用（time.sleep、同步 requests）会卡住整个事件循环**，所有连接一起冻住；耗时同步活要丢线程池。

## 5. 断开与连接登记
客户端关页面、断网，`receive_*` 抛 `WebSocketDisconnect`（带 code）。聊天室/广播要自己维护登记表：
```python
clients: set[WebSocket] = set()

@app.websocket("/ws/{room}")
async def chat(ws: WebSocket, room: str, name: str = "anon"):
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            msg = await ws.receive_text()
            for peer in list(clients):
                await peer.send_json({"from": name, "text": msg})
    except WebSocketDisconnect:
        clients.discard(ws)
```
广播时遍历副本 `list(clients)`，避免边遍历边增删。更稳妥的广播还要对单个 peer 的 send 做 try/except，一个死连接不能拖垮整轮。

## 6. 鉴权与心跳（生产必备）
- 浏览器 `new WebSocket(url)` 不能带自定义头，token 只能放 query 或 Cookie；query 会进访问日志，生产更推荐 Cookie 或连接后第一条消息鉴权。
- 长连接会被中间代理闲置断开，生产要心跳（ping/pong 或业务心跳消息）；uvicorn 有 `--ws-ping-interval` 一类参数。
- 多 worker 部署时连接分散在不同进程，跨进程广播需要 Redis pub/sub 之类的中间层，单进程 set 只够本地/单机。

## 7. 和 SSE 怎么选（联系本项目）
本项目 Agent 流式输出若只是服务器推 token，SSE（阶段1 44-server-sent-events）更简单：普通 HTTP、自动重连、走现有鉴权头。要双向（生成中插话、取消、工具确认回传）才上 WebSocket。示例里用 TestClient 的 `websocket_connect` 在本地验证了双连接广播，没有真开端口；真联调时用浏览器或 websocat 连 `ws://127.0.0.1:8000/ws/lobby`。

## 8. 消息协议要先约定
长连接上没有 HTTP 状态码帮你表达语义，消息格式全靠双方约定。建议每条消息带 `type` 字段（如 welcome/msg/error/ping），前端按 type 分发；错误也用消息表达（`{"type":"error","code":"...","message":"..."}`），而不是直接断连接——断连接只留给鉴权失败、协议违规这类不可恢复情况。示例的 welcome/msg 就是这个路子。协议一旦上线就是契约，改字段要考虑旧客户端，宁可加字段不要改语义。

## 9. 背压与慢消费者
广播时某个客户端网络慢，`await peer.send_json` 会等它，拖住给其他人的发送。简单场景无所谓；严肃场景给每个连接一个发送队列+独立发送任务，队列满了就断开慢消费者。Agent 流式输出同理：模型产 token 的速度和客户端消费速度不一致时，要有缓冲上限，不能无限积压内存。

## 10. 部署注意
- 反向代理（Nginx 等）要配 Upgrade 头透传和足够长的读超时，否则连接被代理掐掉。
- 负载均衡下连接是长驻的，发布新版时旧连接不会自动迁移，要靠客户端断线重连+服务端优雅关闭。
- 单进程连接数受文件描述符上限约束，大规模时调 ulimit 并考虑多进程+Redis 广播。

## 11. 带依赖注入的端点
WebSocket 端点同样能用 Depends，例如把鉴权抽成依赖：
```python
async def require_token(ws: WebSocket, token: str = ""):
    if token != "let-me-in":
        await ws.close(code=4401)
        raise WebSocketDisconnect(code=4401)
    return token

@app.websocket("/ws/secure")
async def secure(ws: WebSocket, token: str = Depends(require_token)):
    await ws.accept()
    await ws.send_text("已授权")
```
注意依赖里拒绝连接的写法和 HTTP 不同：没有 HTTPException 对应的状态码语义，要靠 close code 表达。把鉴权放依赖的好处是多个端点复用、测试时可 dependency_overrides 换掉（25 节）。

## 12. 什么时候不用 WebSocket
- 只是服务器单向推送：SSE 更简单，自带重连和事件 id。
- 低频状态查询：普通 HTTP 轮询或长轮询足够，别为它养长连接。
- 请求—响应型 RPC：HTTP 接口+OpenAPI 文档的收益更大。
判断口诀：双向、低延迟、持续交互三者占其二，再上 WebSocket。

## 常见坑
- 忘了 accept 就 send，连接直接异常。
- 没捕获 WebSocketDisconnect，日志刷 traceback 且连接表泄漏。
- 在端点里同步阻塞，拖死所有连接。
- 把 token 放 query 又不处理日志脱敏。
- 以为框架自带房间/广播——没有，全靠自己维护。

## 本章自检
- [ ] 能说清 accept、close(code)、WebSocketDisconnect 各在何时用
- [ ] 能独立写出带广播和断开清理的聊天室端点
- [ ] 能判断本项目流式输出该用 SSE 还是 WebSocket，并说出理由
