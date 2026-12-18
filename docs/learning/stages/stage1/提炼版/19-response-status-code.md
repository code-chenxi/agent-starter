# 响应状态码（清单 阶段1 19-response-status-code）⭐

提炼版。详细版见 `../详细版/19-response-status-code.md`。
配套代码：`examples/stage1/19_response_status_code.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/response-status-code/

## 一句话

**状态码是接口契约的一部分：创建回 201、已受理回 202、删除无内容回 204**，在装饰器里用 `status_code=` 声明。

## 要点

- 默认成功码是 200，但语义不对时要改：**新建资源 201 Created** 是最常见的修正。
- **202 Accepted**：请求已受理但还没处理完，长任务、异步 Agent 执行适合它，客户端之后再查结果。
- **204 No Content**：成功且没有返回体，典型是 DELETE；此时函数不要再 return 内容。
- 写法：`@app.post("/tasks/", status_code=status.HTTP_201_CREATED)`，**用 `status` 常量不用裸数字**，可读且防打错。
- 也可以直接写整数 `status_code=201`，但团队代码里常量更清楚，IDE 还能补全。
- 状态码声明同时进 OpenAPI 文档，调用方看文档就知道成功时回什么码。
- 需要按情况动态改码时，注入 `Response` 参数改 `response.status_code`，同时仍可 `return` 数据。
- 错误码别用这招硬凑：找不到资源抛 `HTTPException(404)`（24 节），校验失败框架自动 422。
- 2xx 是成功、4xx 是调用方错、5xx 是服务端错；**把业务失败伪装成 200 + `{"ok": false}` 会让监控和重试逻辑全部失效**。

## 最小代码

```python
from fastapi import status

@app.post("/tasks/", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskIn):
    ...

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int):
    ...
```

## 项目对照（agent-starter）

- 现在 `/agent` 无论成败细节都回 200 或抛 422；将来「提交 Agent 任务」应回 202 + 任务 id，轮询接口再回结果。
- 新增「创建会话/保存待办」类接口时回 201，删除会话回 204，前端按码分发不用解析文案。
- 工具执行失败目前抛 422；要区分「模型输出不合法」（422）与「工具内部崩了」（500 或业务码），状态码就是分界线。
- 类比 Spring：`@ResponseStatus(HttpStatus.CREATED)` 或返回 `ResponseEntity`，FastAPI 的 `status_code=` 是前者，注入 `Response` 近似后者。

## 自测题

1. 创建资源成功为什么不用默认的 200？
2. 204 响应里能带 JSON 返回体吗？
3. 动态改状态码又想 return 数据，怎么做？

<details><summary>答案</summary>

1. 201 明确表示「新建了资源」，调用方与监控可据此区分普通成功与创建成功，符合 HTTP 语义。
2. 不能，204 表示无内容，带了也会被忽略或引起客户端解析问题。
3. 注入 `Response` 参数，改 `response.status_code` 后照常 `return` 数据。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/response-status-code/
状态码全表不必背，记住 200/201/202/204、400/401/403/404/409/422、500 即可。
