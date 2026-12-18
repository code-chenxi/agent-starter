# OpenAPI Webhooks（清单 阶段2 29-openapi-webhooks）

官方：https://fastapi.tiangolo.com/advanced/openapi-webhooks/
示例：`examples/stage2/29_openapi_webhooks.py`

## 1. 场景：事件驱动的对外通知
当服务从「被调用」变成「主动通知」：任务完成、状态变更、告警产生，订阅方希望第一时间收到，而不是轮询。Webhook 就是服务端按约定往订阅方 URL POST 事件。OpenAPI 3.1 把 webhooks 写进规范，FastAPI 支持把事件目录声明进 schema，让订阅方看文档就知道有哪些事件、体结构是什么、该实现什么接收端。

## 2. 写法
```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

webhooks = APIRouter()

class AgentFinished(BaseModel):
    task_id: str
    reply: str

@webhooks.post("agent-finished")
def agent_finished(body: AgentFinished):
    """订阅方要实现的接收端点样子。"""
    pass

app = FastAPI(webhooks=webhooks)
```
事件名即路径名（agent-finished），函数体为空——它描述对方的接收端。生成 schema 后顶层多出 webhooks 节点，示例已验证。注意不要把这个 router include 进 app，它不是你的路由。

## 3. 与 callbacks 的分工
- callbacks（28 节）：绑在某个接口上，地址来自本次请求参数，是一次性的「做完告诉我」。
- webhooks（本节）：全局事件目录，订阅关系长期存在，地址是订阅时登记的。
选型看关系形态：单次任务通知用 callbacks 语义，平台级事件订阅用 webhooks。两者都只是文档契约，发送实现都得自己写。

## 4. 真推送要自己做的事
1. **订阅管理**：登记/取消订阅 URL、事件类型、密钥。
2. **签名**：用共享密钥对请求体做 HMAC 放请求头，订阅方验签防伪造；带时间戳防重放。
3. **重试与幂等**：对方 5xx/超时要退避重试；事件带唯一 id，订阅方按 id 去重，因为重试必然导致重复投递。
4. **顺序与丢弃**：不保证严格顺序；多次重试仍失败要记录并可人工重发。
5. **SSRF 防护**：订阅 URL 同样是用户输入，拦截私网地址（同 28 节）。
这套东西做全就是一个小型消息系统，所以现阶段学习项目先理解契约层，真需要时优先考虑成熟方案而非从零造。

## 5. 事件体设计
事件体带：事件 id、事件类型、发生时间、业务数据。结构一旦发布就是契约：加字段兼容，改/删字段要升版本（新事件名或版本号字段）。时间用带时区的 ISO 格式。数据只放必要字段，敏感信息不进事件——订阅方系统未必有同等防护。

## 6. 联系本项目
本项目现在是单机 mock Agent，无订阅方。webhooks 的价值在平台化阶段：Agent 任务完成事件推给其他系统。现阶段只需能读懂文档、区分与 callbacks，并知道声明不产生真实推送。示例明确未真推，只验证 schema 节点。

## 7. 订阅方接收端的要求
文档里要写清对订阅方的期望：收到事件先验签、快速返回 2xx 再异步处理（别让发送方等你的业务逻辑）、按事件 id 去重、容忍乱序与重复。发送方超时通常几秒，接收端处理慢会导致发送方重试、事件翻倍。把这些写进 webhooks 描述，联调成本大降。

## 8. 与消息队列的取舍
Webhook 适合跨组织/跨网络的事件通知；同一系统内部模块间通信，消息队列（可靠投递、消费组、积压监控）通常更合适。别用 webhook 在自己系统内部绕圈子。判断：对方是不是你控制不了的外部系统？是才 webhook。

## 9. 事件目录示例（平台化后）
- agent-finished：任务完成，带 task_id 与结果摘要。
- agent-failed：任务失败，带错误码与可重试标志。
- tool-error：工具调用异常，带工具名与错误类型。
事件命名用名词性、过去式表已发生；每个事件在文档里给示例体。目录宁少勿滥：没人订阅的事件不要发，订阅方只订自己需要的类型。

## 10. 上线检查单
签名与验签、事件 id 与去重、重试退避、失败落库、SSRF 防护、订阅管理、文档契约与示例——七项齐了才开真推送，缺一项就先用轮询。

## 11. 现阶段结论
理解契约与分工即可，本项目暂不实现真推送；出现外部订阅方时按第 10 节检查单逐项落地。

## 12. 与 callbacks 的记忆口诀
一次任务的回信是 callback，长期订阅的广播是 webhook；两者都只是文档，发送靠自己。

## 13. 验签示例（订阅方视角）
```python
import hashlib, hmac

def verify(secret: str, body: bytes, signature: str) -> bool:
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
```
发送方用同一算法对原始请求体签名放请求头；订阅方对收到的原始字节验签，不要先解析 JSON 再重新序列化——字段顺序一变签名就对不上。用 compare_digest 防时序攻击，不要用 == 比签名。

## 14. 记忆句
webhooks 是事件目录加发送系统，文档声明只是其中一页。

## 常见坑
- 以为声明后框架自动推送。
- 事件无签名，接收端被伪造事件打。
- 无事件 id/幂等， retries 导致重复处理。
- 事件体改结构不升版本，订阅方解析崩。
- 订阅 URL 不防 SSRF。

## 本章自检
- [ ] 能写 webhooks 声明并在 schema 里找到事件目录
- [ ] 能区分 webhooks 与 callbacks 的适用场景
- [ ] 能列出真推送要自建的五件事
