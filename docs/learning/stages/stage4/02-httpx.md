# httpx 客户端（清单 配套知识 02-httpx）

## 1. httpx 的定位

httpx 是 requests 的精神续作：API 相似，但补齐了现代需求——异步支持、HTTP/2、类型标注、流式处理。FastAPI 的 TestClient 底层也基于 httpx，所以学它一举两得。

```python
import httpx

resp = httpx.get("https://api.example.com/health", timeout=5.0)
print(resp.status_code, resp.json())
```

一次性调用可以用模块级函数；频繁调用应创建 Client 复用连接池。

## 2. 同步与异步

```python
# 同步：脚本、同步代码里用
with httpx.Client(base_url="https://api.example.com", timeout=10.0) as client:
    resp = client.get("/models")
    resp.raise_for_status()
    data = resp.json()

# 异步：FastAPI 接口、Agent 工具里用
async with httpx.AsyncClient(base_url="https://api.example.com", timeout=10.0) as client:
    resp = await client.post("/chat/completions", json={...})
```

关键纪律：在 `async def` 接口里**绝不能用同步 Client**，它会阻塞事件循环，期间所有其他请求全部排队——这是 FastAPI 性能事故的头号原因。类比 Java：相当于在 Netty 的 EventLoop 线程里做阻塞 IO。

## 3. 超时：必须显式设置

httpx 默认超时 5 秒，但生产代码应按场景显式配置。超时分四段：

```python
timeout = httpx.Timeout(connect=5.0, read=60.0, write=10.0, pool=5.0)
```

- `connect`：建立连接的等待；
- `read`：等对方返回数据的等待——LLM 生成慢，read 要给足（如 60~120 秒）；
- `write`：发送请求体的等待；
- `pool`：从连接池等空闲连接的等待。

超时抛 `httpx.TimeoutException`，捕获后决定重试还是降级返回。**没有超时意识的外部调用，等于把服务可用性交给对方。**

## 4. 连接池与复用

Client 内部维护连接池：同一主机的连接复用，省去重复 TCP+TLS 握手。正确用法是应用级单例：

```python
# 应用启动时创建，关闭时释放（配合 lifespan）
client = httpx.AsyncClient(timeout=httpx.Timeout(connect=5.0, read=60.0))
```

每个请求新建 Client 是常见浪费：握手开销大、连接无法复用、高并发时端口耗尽。连接池大小可用 `httpx.Limits(max_connections=100, max_keepalive_connections=20)` 调整。

## 5. 错误处理分层

```python
try:
    resp = await client.post(url, json=payload)
    resp.raise_for_status()
except httpx.TimeoutException:
    # 超时：可重试或降级
    ...
except httpx.HTTPStatusError as e:
    # 对方返回 4xx/5xx：看 e.response.status_code 与内容
    ...
except httpx.ConnectError:
    # 连不上：DNS、拒绝连接等
    ...
```

注意顺序：`HTTPStatusError` 与网络类异常是两类问题，处理策略不同。4xx 多半是自己请求有问题（重试无用），5xx/超时才值得重试，且重试要带退避、限次数，避免把对方打爆也把自己拖死。

## 6. 流式响应

LLM 打字机效果靠流式读取：

```python
async with client.stream("POST", url, json=payload) as resp:
    resp.raise_for_status()
    async for line in resp.aiter_lines():
        # 逐行解析 SSE 数据
        ...
```

`stream` 上下文里连接保持打开，逐块消费；不用流式时响应体会被完整下载再返回，长生成场景用户要干等几十秒。

## 7. 测试：MockTransport

```python
def handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"ok": True})

transport = httpx.MockTransport(handler)
client = httpx.AsyncClient(transport=transport, base_url="http://test")
```

MockTransport 在传输层拦截请求，**不真连网络**，是测 LLM 调用封装、错误处理分支的利器：可以模拟超时、500、畸形 JSON 等真实环境难复现的情况。

## 8. 与本项目的关系

第 2 周起 starter 调模型 API：无论用官方 SDK 还是手写 httpx，超时、重试、错误分层、流式读取这四件事都要落实。Agent 工具层调用外部 API 同理。把 httpx 封装成项目内的统一客户端模块，配置（base_url、Key、超时）集中管理，测试时换 MockTransport。

## 常见坑

- **异步接口里用同步 Client**：阻塞事件循环，全站变慢。
- **不设/乱设超时**：read 太短把 LLM 正常生成掐断，太长把故障拖成雪崩。
- **不查状态码直接 .json()**：错误响应被当成功数据解析，报错位置离病因十万八千里。
- **每请求新建 Client**：连接不复用，高并发时端口与延迟双爆。
- **无脑重试**：4xx 也重试、无退避重试，故障时自我放大流量。
- **把 Key 打进日志**：请求头日志要脱敏，Authorization 永不落盘。

## 本章自检

- [ ] 能写出同步/异步两种 Client 用法并说清选择理由；
- [ ] 能解释四段超时各自含义，知道 LLM 场景 read 怎么设；
- [ ] 能分层处理超时、HTTP 状态错误、连接错误；
- [ ] 知道连接池复用的正确姿势；
- [ ] 能用 MockTransport 写不真连网络的测试。
