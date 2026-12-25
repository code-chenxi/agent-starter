# OpenAPI 回调

清单：[阶段2 28-openapi-callbacks](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/openapi-callbacks/（MIT 许可）

## 本节目标

- 能写 callbacks 声明并在 /openapi.json 里找到它
- 能说清框架做与不做的事
- 知道真发回调的 SSRF 防护与重试要求

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 场景：异步任务提交后，对方给一个 callback_url，你完成后 POST 通知它——回调的请求/响应结构要写进文档对方才知道怎么接。
- 写法：单独建 APIRouter 定义回调端点样子（路径可用 `{$request.body.callback_url}` 引用请求字段），接口装饰器加 `callbacks=router.routes`。
- **它只进 OpenAPI schema，不产生真实路由、不真发请求**；发送逻辑自己用 httpx 写。
- 回调端点函数体是空的（pass），它描述的是「对方要实现的接口」，不是你的接口。
- 真发回调要自己处理：超时、重试、签名、对方返回非 2xx 怎么办。

</details>

## 最小示例

```python
callbacks = APIRouter()

@callbacks.post("{$request.body.callback_url}/done")
def task_done(event: DoneEvent):
    pass

@app.post("/tasks", callbacks=callbacks.routes)
def create_task(task: TaskIn):
    return {"task_id": "t-1"}
```

## 项目对照（agent-starter）

Agent 长任务（跑几分钟的工具链）不适合 HTTP 干等：提交返回 task_id，完成后回调通知，或让对方轮询。callbacks 就是把「完成通知长什么样」写进文档。示例验证了 schema 里出现回调声明，且没有真发请求。

## 一问一答（自测题）

**问**：callbacks 声明后，框架会做什么、不会做什么？
2. `{$request.body.callback_url}` 是什么意思？
3. 真发回调前要防什么攻击？

<details><summary>看答案</summary>
1. 会写进 OpenAPI 文档；不会注册路由、不会真发请求。
2. 回调地址取自请求体的 callback_url 字段，是运行时表达式。
3. SSRF：用户填内网地址让你的服务器去打内网服务。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**callbacks 是写进 OpenAPI 文档的契约：声明「任务完成后我会回调你这个地址」，框架不会替你真发。**

- 以为声明了 callbacks 框架会自动回调——不会，文档与实现是两回事。
- callback_url 是用户输入，真发时要防 SSRF（别让它指向内网地址）。
