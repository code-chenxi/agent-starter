# httpx 客户端（清单 阶段4 02-httpx）

## 一句话

**httpx 是现代 Python HTTP 客户端，同步/异步双模式**，是调用 LLM API、第三方接口的标准工具，类比 Java 的 OkHttp/RestClient。

## 要点

- **同步用 `httpx.Client`，异步用 `httpx.AsyncClient`**，接口设计一致，FastAPI 里优先异步版不阻塞事件循环。
- **必须设超时**：`timeout=10.0` 或分段超时（连接/读取），没超时的请求能把服务拖死。
- **连接池复用**：Client 对象长期复用，不要每个请求新建一个，否则每次都重新建连+TLS 握手。
- **错误分两类**：网络错误抛异常（`httpx.ConnectError` 等），HTTP 错误状态码要主动 `raise_for_status()`。
- **测试用 MockTransport**：不真连网络也能测调用逻辑，与 pytest 打桩配合。

## 项目对照

- 第 2 周接哆啦小站 DeepSeek，底层就是 httpx 发 Chat Completions 请求（或 SDK 内部使用）。
- Agent 工具调用外部 API（天气、搜索等）也走 httpx，超时与重试策略要统一。
- 流式响应（SSE）用 `client.stream()` 逐块读，是打字机效果的基础。

## 常见误解

- 以为 requests 就够了——**requests 只有同步**，在 FastAPI 异步接口里会阻塞整个事件循环。
- 以为请求失败都会抛异常——4xx/5xx 默认不抛，不查状态码会把错误当成功解析。

## 自测题

1. 为什么 FastAPI 里优先用 AsyncClient？
2. 不设超时有什么风险？
3. HTTP 500 时 httpx 默认抛异常吗？怎么让它抛？

<details>
<summary>折叠答案</summary>

1. 同步请求会阻塞事件循环，一个慢请求拖住所有并发；异步版等待时让出控制权。
2. 对方不响应时请求无限挂起，连接与任务堆积，最终拖垮服务。
3. 默认不抛；调用 `resp.raise_for_status()` 后 4xx/5xx 会抛 `HTTPStatusError`。

</details>

## 示例

运行 `examples/stage4/02_httpx.py`：用 MockTransport 模拟接口响应，演示同步/异步调用与超时配置，不真连网络。
