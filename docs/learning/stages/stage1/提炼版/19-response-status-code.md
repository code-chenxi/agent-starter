# 响应状态码⭐

清单：[阶段1 19-response-status-code](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/response-status-code/

## 本节目标

- 能为创建、受理、删除、查询四类操作选对成功状态码。
- 会在装饰器声明状态码，也会用注入 `Response` 动态改码。
- 理解状态码是契约而非装饰，能落到 agent-starter 的接口设计。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 默认成功码是 200，但语义不对时要改：**新建资源 201 Created** 是最常见的修正。
- **202 Accepted**：请求已受理但还没处理完，长任务、异步 Agent 执行适合它，客户端之后再查结果。
- **204 No Content**：成功且没有返回体，典型是 DELETE；此时函数不要再 return 内容。
- 写法：`@app.post("/tasks/", status_code=status.HTTP_201_CREATED)`，**用 `status` 常量不用裸数字**，可读且防打错。
- 也可以直接写整数 `status_code=201`，但团队代码里常量更清楚，IDE 还能补全。
- 状态码声明同时进 OpenAPI 文档，调用方看文档就知道成功时回什么码。
- 需要按情况动态改码时，注入 `Response` 参数改 `response.status_code`，同时仍可 `return` 数据。
- 错误码别用这招硬凑：找不到资源抛 `HTTPException(404)`（24 节），校验失败框架自动 422。
- 2xx 是成功、4xx 是调用方错、5xx 是服务端错；**把业务失败伪装成 200 + `{"ok": false}` 会让监控和重试逻辑全部失效**。

</details>

## 最小示例

```python
from fastapi import status

@app.post("/tasks/", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskIn):
    ...

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int):
    ...
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/tasks&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">status_code=status.HTTP_201_CREATED</span>)<br>
def create_task(task: TaskIn):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return save(task)<br>
<br>
@app.get(&quot;/tasks/{task_id}/peek&quot;)<br>
def peek_task(task_id: int, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">response: Response</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if task_id not in _tasks:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">response.status_code = status.HTTP_404_NOT_FOUND</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;detail&quot;: &quot;task not found&quot;}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">status_code=201</b>：创建成功用 201，声明在装饰器里，文档同步显示</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">注入 Response</b>：需要运行时动态改码时注入 Response 对象</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">动态改码</b>：改的是这次响应的状态码，业务错误更推荐抛 HTTPException</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 现在 `/agent` 无论成败细节都回 200 或抛 422；将来「提交 Agent 任务」应回 202 + 任务 id，轮询接口再回结果。
- 新增「创建会话/保存待办」类接口时回 201，删除会话回 204，前端按码分发不用解析文案。
- 工具执行失败目前抛 422；要区分「模型输出不合法」（422）与「工具内部崩了」（500 或业务码），状态码就是分界线。
- 类比 Spring：`@ResponseStatus(HttpStatus.CREATED)` 或返回 `ResponseEntity`，FastAPI 的 `status_code=` 是前者，注入 `Response` 近似后者。

## 增补：一问一答（自测题）

1. 创建资源成功为什么不用默认的 200？
   <details><summary>看答案</summary>
   201 明确表示「新建了资源」，调用方与监控可据此区分普通成功与创建成功，符合 HTTP 语义。
   </details>
2. 204 响应里能带 JSON 返回体吗？
   <details><summary>看答案</summary>
   不能，204 表示无内容，带了也会被忽略或引起客户端解析问题。
   </details>
3. 动态改状态码又想 return 数据，怎么做？
   <details><summary>看答案</summary>
   注入 `Response` 参数，改 `response.status_code` 后照常 `return` 数据。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**固定成功码写装饰器 status_code，动态改码注入 Response**。创建 201、删除无内容 204、默认 200。

## 延伸

状态码全表不必背，记住 200/201/202/204、400/401/403/404/409/422、500 即可。
