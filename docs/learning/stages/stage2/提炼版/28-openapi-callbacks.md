# OpenAPI 回调（清单 阶段2 28-openapi-callbacks）

官方：https://fastapi.tiangolo.com/advanced/openapi-callbacks/
示例：`examples/stage2/28_openapi_callbacks.py`

## 一句话
**callbacks 是写进 OpenAPI 文档的契约：声明「任务完成后我会回调你这个地址」，框架不会替你真发。**

## 要点
- 场景：异步任务提交后，对方给一个 callback_url，你完成后 POST 通知它——回调的请求/响应结构要写进文档对方才知道怎么接。
- 写法：单独建 APIRouter 定义回调端点样子（路径可用 `{$request.body.callback_url}` 引用请求字段），接口装饰器加 `callbacks=router.routes`。
- **它只进 OpenAPI schema，不产生真实路由、不真发请求**；发送逻辑自己用 httpx 写。
- 回调端点函数体是空的（pass），它描述的是「对方要实现的接口」，不是你的接口。
- 真发回调要自己处理：超时、重试、签名、对方返回非 2xx 怎么办。

## 和本项目对照
Agent 长任务（跑几分钟的工具链）不适合 HTTP 干等：提交返回 task_id，完成后回调通知，或让对方轮询。callbacks 就是把「完成通知长什么样」写进文档。示例验证了 schema 里出现回调声明，且没有真发请求。

## 最小骨架
```python
callbacks = APIRouter()

@callbacks.post("{$request.body.callback_url}/done")
def task_done(event: DoneEvent):
    pass

@app.post("/tasks", callbacks=callbacks.routes)
def create_task(task: TaskIn):
    return {"task_id": "t-1"}
```

## 易错提醒
- 以为声明了 callbacks 框架会自动回调——不会，文档与实现是两回事。
- callback_url 是用户输入，真发时要防 SSRF（别让它指向内网地址）。

## 自测
1. callbacks 声明后，框架会做什么、不会做什么？
2. `{$request.body.callback_url}` 是什么意思？
3. 真发回调前要防什么攻击？

<details><summary>答案</summary>

1. 会写进 OpenAPI 文档；不会注册路由、不会真发请求。
2. 回调地址取自请求体的 callback_url 字段，是运行时表达式。
3. SSRF：用户填内网地址让你的服务器去打内网服务。

</details>
