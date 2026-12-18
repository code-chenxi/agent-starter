# 响应状态码（清单 阶段1 19-response-status-code）⭐

详细版。提炼版见 `../提炼版/19-response-status-code.md`。
配套代码：`examples/stage1/19_response_status_code.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/response-status-code/

## 学习目标

- 能为创建、受理、删除、查询四类操作选对成功状态码。
- 会在装饰器声明状态码，也会用注入 `Response` 动态改码。
- 理解状态码是契约而非装饰，能落到 agent-starter 的接口设计。

## 1. 为什么默认 200 不够

FastAPI 接口默认成功回 200 OK。查询接口回 200 没问题，但「创建了一条新资源」和「查到了已有资源」是两种结果，HTTP 为此准备了不同状态码。
**状态码是给程序看的信号**：前端框架、监控告警、重试策略、网关日志都按码分发；把所有结果都塞进 200 再靠解析 JSON 里的 `ok` 字段判断，等于把这套基础设施全部绕开。
类比 Spring：`@ResponseStatus` 声明的正是这件事，FastAPI 把它做成装饰器参数。

## 2. 三个最常用的成功码

```python
from fastapi import status

@app.post("/tasks/", status_code=status.HTTP_201_CREATED)
def create_task(task: TaskIn) -> TaskOut:
    ...

@app.post("/tasks/{task_id}/run", status_code=status.HTTP_202_ACCEPTED)
def run_task(task_id: int):
    return {"task_id": task_id, "state": "queued"}

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int):
    _tasks.pop(task_id, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

- **201 Created**：新建资源成功，响应体通常是新建对象（含服务端生成的 id）。
- **202 Accepted**：已受理、未完成。响应体给任务 id 或状态，客户端之后轮询或等回调。Agent 长任务、导出报表、发邮件都属此类。
- **204 No Content**：成功且无返回体，DELETE 的标准答案。函数不要 return 数据，示例显式返回空 `Response` 并断言 `r.text == ""`。
- 其余 2xx 按需：200 查询/更新成功，206 部分内容（断点续传）等，教程阶段先掌握这四个。

写法上**优先 `status.HTTP_201_CREATED` 常量**：裸数字 201 容易和 210 之类打错且无语义，常量名自带说明，IDE 可补全。

## 3. 声明位置与文档联动

`status_code=` 写在路径操作装饰器里，与 `response_model=` 并列：

```python
@app.post("/tasks/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
```

它同时进入 OpenAPI 文档：调用方在 `/docs` 里就能看到成功码，不必试错。改码时只改这一处，文档自动同步。
注意它只声明**成功路径**的码；错误路径的码由 `HTTPException`（24 节）和校验失败的自动 422 决定，想在文档里声明错误码结构是进阶主题（additional responses）。

## 4. 动态改码：注入 Response

有些接口的成功码取决于运行时情况，例如「查到了回 200，没查到想回 404 但仍带说明体」：

```python
@app.get("/tasks/{task_id}/peek")
def peek_task(task_id: int, response: Response):
    if task_id not in _tasks:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"detail": "task not found"}
    return _tasks[task_id].model_dump()
```

- 参数里声明 `response: Response`，FastAPI 注入一个可写的响应对象；改它的 `status_code`（或 headers）后照常 `return` 数据，框架把两者合并。
- 这种写法适合「改码/加头但保留自动序列化」的场景；若要完全接管响应体，直接 `return Response(...)` 或 `JSONResponse`（进阶主题）。
- 但**错误情况优先抛 `HTTPException`**：语义更清楚，还能被异常处理器统一加工（24 节）。注入 Response 改错误码是备选，不是首选，示例只是演示机制。

## 5. 落到 agent-starter ⭐

当前 `app.py` 只有 `/health` 与 `/agent`，成功一律 200、失败抛 422。按本节规划后续接口：

- `POST /agent` 同步执行保持 200；若改成「提交任务、异步执行」，应回 **202 + task_id**，另设 `GET /tasks/{id}` 查状态与结果——这正是 Agent 产品常见的形态。
- 将来「创建会话」「保存待办」回 **201** 并带新对象；「删除会话」回 **204** 无体。
- 失败分界要想清：模型输出结构不合法、未知工具属于调用/模型侧问题，现用 422 合理；工具内部未预料的崩溃应是 **500** 并记录日志，不要一律压成 422 把服务端 bug 藏起来。
- 前端与测试按码断言：示例里每个接口都断言了状态码，这应成为项目测试的习惯（49-testing 已学）。

## 6. 常见坑

- **204 还 return JSON**：内容会被丢弃或让客户端解析报错，删除接口就老老实实无体。
- **创建接口忘了改 201**：功能没坏，但契约不规范，调用方按文档对接时容易误判。
- **所有业务失败都 200 + `{"ok": false}`**：监控看不到错误率，HTTP 客户端的重试/熔断全部失效。
- **裸数字打错**：`status_code=210` 不会报错只会语义全错，用常量避免。
- **注入 Response 后又 return Response 对象混用**：二选一，要么改注入对象后 return 数据，要么直接 return 完整 Response。
- **把 401/403 混用**：401 是没认证（不知道你是谁），403 是已认证但没权限（34 节安全总览再分）。

## 本章自检

- [ ] 能说清 200/201/202/204 各自的适用场景并各举一例。
- [ ] 能写出装饰器声明与注入 Response 两种改码方式，并说清何时用哪种。
- [ ] 能指出 agent-starter 哪个未来接口该用 202、哪个该用 201/204。
- [ ] 运行示例，确认 201/202/404/204 四处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/response-status-code/
