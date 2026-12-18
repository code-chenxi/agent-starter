# OpenAPI 回调（清单 阶段2 28-openapi-callbacks）

官方：https://fastapi.tiangolo.com/advanced/openapi-callbacks/
示例：`examples/stage2/28_openapi_callbacks.py`

## 1. 场景：异步任务的完成通知
有些任务跑得久：提交请求不能干等几分钟。常见模式是提交立刻返回 task_id，任务完成后服务端主动 POST 一个通知到对方给的 callback_url。问题是：这个通知的地址格式、请求体结构、期望响应，对方怎么知道？OpenAPI callbacks 就是把这份契约写进接口文档，和普通接口定义放在一起，对方看文档就能实现接收端。

## 2. 写法
```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

callbacks = APIRouter()

class DoneEvent(BaseModel):
    task_id: str
    result: str

@callbacks.post("{$request.body.callback_url}/done")
def task_done(event: DoneEvent):
    """对方要实现的接收端点样子。"""
    pass

app = FastAPI()

class TaskIn(BaseModel):
    text: str
    callback_url: str

@app.post("/tasks", callbacks=callbacks.routes)
def create_task(task: TaskIn):
    return {"task_id": "t-1", "status": "accepted"}
```
- 回调路由器是独立的 APIRouter，不 include 进 app；它的路由只作为文档素材传给接口的 callbacks 参数。
- 路径里的 `{$request.body.callback_url}` 是 OpenAPI 运行时表达式：回调基地址取自本次请求的 callback_url 字段，后面拼 /done。
- 回调函数体为空，因为它描述的是对方的接口；你的服务器不会执行它。

## 3. 它不做什么（最重要）
声明 callbacks 后：OpenAPI schema 里多出 callbacks 节点，/docs 里能看到。仅此而已。框架不会在任务完成时自动发请求、不会重试、不会验签。真发送要自己写：
```python
async with httpx.AsyncClient(timeout=5) as client:
    await client.post(f"{task.callback_url}/done",
                      json={"task_id": task_id, "result": result})
```
并处理超时、对方 5xx、重试退避、最终失败记录。把「文档契约」和「发送实现」分开想，就不会误以为声明等于实现。

## 4. 安全：SSRF 防护
callback_url 是用户输入，你的服务器会主动去请求它——这正是 SSRF 的入口：填 http://169.254.169.254/ 或内网服务地址，就能借你的服务器打内网。真上线前至少：只允许 https、解析域名后拦截私网/回环地址、限制重定向、设短超时。学习项目本地演示无此风险，但概念要先建立，示例没有真发请求。

## 5. 与轮询、WebSocket 的取舍
- 轮询：对方定时查 GET /tasks/{id}，实现最简单，延迟与请求量换简单。
- 回调/Webhook：实时，但对方要有公网可达的接收端，还要处理重试与幂等。
- WebSocket/SSE：连接保持期间推送，适合在线交互，不适合离线通知。
本项目现阶段同步 /agent 足够；出现长任务时先轮询，真需要实时通知再上回调。

## 6. 联系本项目
若 Agent 任务变长（多步工具链），演进路径：POST /tasks 返回 task_id → 后台执行 → 完成回调或轮询查询。callbacks 文档先行能让调用方提前开发接收端。示例已验证 schema 中出现 task_done 回调声明，且明确没有真发请求。

## 7. 回调的可靠性设计
真发回调时按「至少一次投递」设计：发送失败退避重试（如 1m/5m/30m），事件带唯一 id 让对方幂等去重，最终失败落库可人工重发。对方返回 4xx 通常是契约问题，重试无意义，应记录并告警；5xx/超时才重试。回调请求带签名头（HMAC）让对方验真，带时间戳防重放。这些与 29 节 webhooks 的发送要求基本一致，区别只在订阅关系形态。

## 8. 文档契约的维护
回调体结构改动要同步改 callbacks 声明并通知调用方；只加可选字段是兼容的，改字段名/类型是破坏性的。把回调示例写进模型 examples，/docs 里对方能直接看到样例。契约测试：用声明的模型校验你真发出去的 payload，防止实现与文档悄悄漂移。

## 9. 完整时序（长任务）
1. 调用方 POST /tasks，带 callback_url，拿到 task_id 与 accepted。
2. 服务端后台执行，状态可经 GET /tasks/{id} 轮询兜底。
3. 完成时 POST callback_url/done，体为 DoneEvent，带签名与事件 id。
4. 对方验签、去重、返回 2xx；非 2xx 按策略重试。
轮询兜底不能省：回调可能因对方宕机丢失，状态查询是最终真相来源。

## 10. 先做哪一步
本项目现阶段先做轮询版长任务（提交+查状态），callbacks 文档声明可以先写，发送逻辑等真有调用方再实现。

## 11. 发送端伪代码
```python
async def notify_done(task, result):
    payload = {"task_id": task.id, "result": result}
    for delay in (0, 60, 300, 1800):
        if delay:
            await asyncio.sleep(delay)
        try:
            r = await http.post(task.callback_url + "/done", json=payload, timeout=5)
            if r.status_code < 300:
                return True
            if r.status_code < 500:
                break  # 契约问题，重试无意义
        except httpx.HTTPError:
            continue
    record_failed_callback(task.id, payload)  # 落库待人工重发
    return False
```
要点：重试只针对超时与 5xx，4xx 直接停；最终失败必须留痕，不能静默丢弃。

## 常见坑
- 以为声明即自动发送，任务完成没人通知。
- 回调路由器误 include 进 app，凭空多出怪路由。
- 不防 SSRF，用户填内网地址。
- 回调无重试/无记录，对方临时宕机就丢通知。
- 回调体结构改了不更新文档契约，对方接收端解析失败。

## 本章自检
- [ ] 能写 callbacks 声明并在 /openapi.json 里找到它
- [ ] 能说清框架做与不做的事
- [ ] 知道真发回调的 SSRF 防护与重试要求
