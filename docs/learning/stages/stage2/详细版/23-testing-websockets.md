# 测试 WebSockets（清单 阶段2 23-testing-websockets）

官方：https://fastapi.tiangolo.com/advanced/testing-websockets/
示例：`examples/stage2/23_testing_websockets.py`

## 1. 基本用法
TestClient 对 WebSocket 的支持就是一个方法：`websocket_connect`。它返回上下文管理器，进入时完成握手，退出时关闭连接。
```python
from fastapi.testclient import TestClient

client = TestClient(app)
with client.websocket_connect("/ws/echo") as ws:
    ws.send_text("ping")
    assert ws.receive_text() == "echo:ping"
```
send/receive 三组方法与服务端一一对应（text/json/bytes）。receive 是同步阻塞的：等不到消息就一直等，所以测试的收发顺序必须和服务端协议严格对齐，否则测试挂死而不是报错——这是 WebSocket 测试和 HTTP 测试最大的手感差别。给 pytest 配超时（如 pytest-timeout）能把挂死变成失败，值得加。

## 2. 传参：query、headers、cookies
连接 URL 可带查询参数（token 常放这里）；`websocket_connect(url, headers={...}, cookies={...})` 传头和 Cookie。注意真实浏览器不能自定义头，但测试客户端可以——别写出「测试能过、浏览器连不上」的鉴权方式，测试方式要贴近真实客户端。

## 3. 测拒绝与关闭码
服务端在 accept 前 `close(code=4401)` 拒绝时，客户端这边 receive 抛 `WebSocketDisconnect`，其 `code` 属性就是关闭码：
```python
try:
    with client.websocket_connect("/ws/echo?token=wrong") as ws:
        ws.receive_text()
    raise AssertionError("应当被拒绝")
except WebSocketDisconnect as e:
    assert e.code == 4401
```
正常结束也要测：发 "bye" → 收到告别消息 → 服务端 close(1000)。关闭码是协议的一部分，约定了就该有测试守着，前端靠它区分「未授权」和「网络断」。

## 4. 多连接与广播测试
嵌套两个 `websocket_connect` 模拟两个用户：A 发消息，断言 A、B 都收到广播。顺序设计要点：先把两个连接都建好并消费掉各自的 welcome 消息，再发业务消息；每发一条就把每个连接该收的都收完，避免消息在队列里错位导致断言对错对象。阶段2 20 的示例就是这种写法。

## 5. 联系本项目
当前项目无 WebSocket。若 Agent 加流式通道，建议测试清单：
- 正常：连上 → 发问题 → 逐条收 token → 收到结束帧。
- 鉴权：错 token → 4401。
- 取消：生成中发 stop → 收到取消确认且连接可继续用或按约定关闭。
- 断开清理：客户端直接退出 with → 服务端连接登记表清掉（可通过后续广播不报错间接验证）。

## 6. 给测试加超时与隔离
receive 阻塞挂死是这类测试头号事故。给 pytest 装 pytest-timeout 并设全局超时，挂死变失败、还能定位到具体用例。隔离方面：连接登记表（如示例的 clients 集合）是模块级状态，测试间若残留连接，后续广播断言会莫名多收消息；每个测试用新 app 或在 fixture 里清空登记表。退出 with 时连接自动关闭，服务端清理是异步发生的，紧接着断言登记表为空可能偶发失败，必要时给一点等待或通过下一次广播间接验证。

## 7. 测协议细节而不仅是通断
除了收发内容，还应测：消息 type 字段与约定一致、错误消息的 code、服务端主动消息（welcome/心跳）的顺序、大消息/二进制帧、非法 JSON 时服务端回 error 而不是断连。协议是前后端契约，测试就是契约的可执行版本；前端联调出问题时先跑这组测试，能立刻分清是哪边偏离了约定。

## 8. 什么时候要真起服务器测
TestClient 测的是应用逻辑，不测真实网络层：代理 Upgrade 配置、TLS、真实浏览器行为、断线重连都要靠真起 uvicorn + 浏览器/websocat 手工或端到端测试验证。上线前至少手工连一次真实环境，别只信进程内测试全绿。

## 9. 完整测试文件形态
```python
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest

client = TestClient(app)

def test_echo():
    with client.websocket_connect("/ws/echo?token=let-me-in") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "echo:ping"

def test_rejected():
    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect("/ws/echo?token=bad") as ws:
            ws.receive_text()
    assert exc.value.code == 4401
```
示例文件就是这个形态，可直接 `pytest examples/stage2/23_testing_websockets.py` 跑。把连接参数（token 等）抽成 fixture/常量，协议改了只改一处。

## 10. 断言粒度
别只断言「收到了消息」，要断言完整结构：type、关键字段、顺序。流式场景断言 token 序列拼接结果等于全文，并单独断言结束帧存在。断言太松，协议悄悄变了测试还绿，联调时才爆。

## 11. 与 HTTP 测试的复用
同一 app 的 HTTP 接口和 WebSocket 端点共用一个 TestClient 即可，鉴权 fixture、dependency_overrides 也共用。典型组合测试：先 HTTP 建任务，再 WebSocket 订阅进度，断言收到完成帧——这种跨协议用例最能抓集成问题，值得为关键流程写一条。

## 12. 先写哪三条
正常往返、鉴权拒绝码、正常关闭——三条守住协议骨架，广播/流式细节再逐步补。

## 常见坑
- receive 顺序与服务端发送顺序错位，测试挂死无报错。
- 只测 happy path，不测拒绝/关闭码，前端联调才发现语义对不上。
- 测试里用自定义头鉴权，浏览器真实环境根本发不出。
- 忘记消费 welcome/心跳等服务端主动消息，后续断言整体错位一位。

## 本章自检
- [ ] 能写回声往返、拒绝连接、多连接广播三类测试
- [ ] 知道 receive 阻塞的后果及防挂死手段
- [ ] 能列出本项目流式通道上线前要测的四种情况
