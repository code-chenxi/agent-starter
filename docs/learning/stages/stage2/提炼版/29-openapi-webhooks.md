# OpenAPI Webhooks（清单 阶段2 29-openapi-webhooks）

官方：https://fastapi.tiangolo.com/advanced/openapi-webhooks/
示例：`examples/stage2/29_openapi_webhooks.py`

## 一句话
**webhooks 是独立于具体接口的事件目录：声明「我会主动推这些事件给你」，同样只进文档、不真推。**

## 要点
- 与 callbacks 的区别：**callbacks 绑在某个接口上**（这次请求的回调），**webhooks 是全局事件清单**（订阅后长期接收，如 agent-finished）。
- 写法：建 APIRouter 定义事件端点样子，`FastAPI(webhooks=router)` 传入；事件名就是路径名。
- **只进 OpenAPI schema 的 webhooks 节点**，不注册真路由、不真推送；发送、签名、重试、幂等全自己实现。
- 订阅方要实现接收端并验签；事件体结构就是契约，改结构要版本化。
- 需要 OpenAPI 3.1（FastAPI 0.99+），老工具链可能不认 webhooks 节点。

## 和本项目对照
以后 Agent 平台化：任务完成、工具报错等事件推给订阅方，webhooks 文档就是事件目录。现阶段用不上，先理解它和 callbacks 的分工。示例验证了 schema 里出现 agent-finished 事件，且没有真推送。

## 最小骨架
```python
webhooks = APIRouter()

@webhooks.post("agent-finished")
def agent_finished(body: AgentFinished):
    pass

app = FastAPI(webhooks=webhooks)
```

## 易错提醒
- 声明不等于推送；没写发送逻辑就什么都不会发生。
- 事件推送要签名（如 HMAC），否则订阅方无法分辨真假事件。

## 自测
1. webhooks 和 callbacks 的核心区别？
2. 声明 webhooks 后框架会真推事件吗？
3. 订阅方为什么要验签？

<details><summary>答案</summary>

1. callbacks 绑单个接口的本次回调；webhooks 是全局事件目录。
2. 不会，只写进 OpenAPI 文档，发送逻辑自己实现。
3. 防伪造事件打到接收端，确认事件确实来自你的服务。

</details>
