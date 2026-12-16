# 第 1 周学习笔记：FastAPI 原理回补

背景：第 1 周先把 starter 的校验、错误处理和测试做完，再回头补原理。以下全部对照本仓库 `app.py` 讲解。

## 第 1 节：FastAPI 到底在干什么

没有框架时，收到一个 HTTP 请求要自己做完一整套：监听端口、读字节、拆路径和方法、解析 JSON、校验字段、调用业务逻辑、把结果拼回 JSON 并带上状态码发回去。这一整套是 Web 框架的活。

FastAPI 把这套包了，开发者只写中间的业务逻辑。对应到 `app.py`：

- `app = FastAPI(title="Mock Agent")`：创建应用对象，内部有一张「路径 → 函数」的登记表
- `@app.post("/agent")`：往登记表写一行——POST 请求打到 `/agent` 时调用下面这个函数
- `def agent(req: AgentRequest)`：参数类型标注触发请求体 JSON 的解析与校验，校验通过才进入函数
- `return {...}`：返回普通 dict，FastAPI 自动转成 JSON 响应，状态码默认 200
- `raise HTTPException(422, detail=...)`：主动中断，FastAPI 转成 422 响应

两个配角：

- **uvicorn**：真正监听端口、收发字节的服务器；FastAPI 本身不开端口
- **TestClient**：测试时跳过网络，在进程内模拟请求喂给 FastAPI，所以跑测试不用先启动服务器

一句话：**uvicorn 管网络，FastAPI 管翻译和分发，业务函数管逻辑。**

## 第 2 节：装饰器与路由

`@app.post("/agent")` 不是注释，也不是给函数加魔法。它在 Python 导入 `app.py` 时就执行，分两步：

1. `app.post("/agent")` 先被调用，返回一个「登记员」函数
2. 登记员接收下面定义的 `agent` 函数，把「POST + /agent → agent 函数」写进应用的路由表，然后原样返回函数本身

所以装饰器语法等价于：

```python
def agent(req): ...
agent = app.post("/agent")(agent)
```

关键后果：

- **登记发生在导入时**，不是请求到来时。程序一启动，路由表就建好了；请求来了只是查表
- **函数本身没变**。`health()` 仍然可以直接调用并返回 dict，装饰器只是顺手登记了一行
- **路由按「方法 + 路径」匹配**。路径不存在返回 404；路径存在但方法不对（如 GET 打 `/agent`）返回 405
- FastAPI 还自动登记了 `/docs`、`/openapi.json` 等路由，所以文档页不用自己写

### 和 Java / Spring 的对照

| 本仓库 | Spring 对应 |
|---|---|
| `@app.post("/agent")` | `@PostMapping("/agent")` |
| `agent()` 函数 | Controller 方法（Python 不需要类，函数直接登记路径） |
| `req: AgentRequest` | `@RequestBody` + `@Valid`（FastAPI 靠类型标注驱动绑定与文档生成） |
| `AgentRequest` 约束 | DTO 上的 `@Size` 等校验注解 |
| `raise HTTPException(422, ...)` | `ResponseStatusException` / `@ExceptionHandler` |
| uvicorn | 内嵌 Tomcat |
| 路由表分发 | `DispatcherServlet` + `HandlerMapping` |

## 第 3 节：Pydantic 校验

Pydantic 模型是「数据长什么样」的声明。继承 `BaseModel` 后，类属性就是字段定义，实例化时自动校验，不合法直接抛 `ValidationError`，不会产生半成品对象。

`AgentRequest` 里三层规则：

- `text: str`：类型必须是字符串。传数字 `123` 直接失败，不做隐式转换
- `Field(min_length=1, max_length=500)`：声明式约束，相当于 DTO 上的校验注解
- `@field_validator("text")`：自定义校验。先 `strip()` 去空白，为空抛 `ValueError`；返回值会替换原值，所以校验同时完成了数据规范化——函数里拿到的 `req.text` 已经是干净的

校验发生的时机分两种：

- **请求体**：FastAPI 在调用 `agent()` 之前自动校验。失败时函数根本不执行，FastAPI 直接返回 422 并附带结构化错误详情（哪个字段、什么问题）
- **模型输出**：`ToolCall` 不是 HTTP 请求，没人自动校验，所以代码里手动 `ToolCall.model_validate(...)`，自己捕获 `ValidationError` 转成 422。同一套校验机制，两个入口

`ToolCall.args` 用 `Field(default_factory=dict)` 给默认值：模型没传 `args` 时自动补空字典；用工厂函数而不是直接写 `{}`，是为了每个实例拿到独立的字典，不共享可变默认值。

## 第 4 节：错误处理

状态码是接口和调用方之间的合同，先分清是谁的问题：

| 状态码 | 含义 | 本仓库的例子 |
|---|---|---|
| 200 | 成功 | 工具正常执行并返回结果 |
| 404 | 路径不存在 | GET `/nope` |
| 405 | 路径存在、方法不对 | GET `/agent`（只登记了 POST） |
| 422 | 请求能解析，但内容不合法 | 空白输入、未知工具、模型输出结构错误、工具执行失败 |
| 500 | 服务器自己的 bug，未预料的异常 | 代码崩溃、漏处理的情况 |

为什么工具失败用 422 而不是 500：除零、参数错误是「这次请求的内容有问题」，换个输入就能成功，属于调用方能修正的错误；500 表示「服务器坏了」，调用方重试也没用，还会触发告警。把可预期失败标成 500，会让监控分不清真故障和坏输入。

`raise HTTPException(status_code=422, detail="...")` 的机制：抛出后 FastAPI 中断当前函数，把异常转成 JSON 响应 `{"detail": "..."}`。不需要自己拼响应。注意两种 422 的 `detail` 形状不同：

- 自己抛的：`detail` 是字符串
- Pydantic 请求校验失败时 FastAPI 自动生成的：`detail` 是列表，每项含字段位置和错误原因

没被捕获的异常会变成 500，响应体不暴露堆栈（堆栈只进服务器日志）。所以原则是：可预期的失败主动抛 `HTTPException` 给明确原因；不可预期的让它 500 并靠日志排查，不要用宽泛的 `except` 把真 bug 吞成假成功——这正是第 1 周把「200 + 兜底文案」改掉的原因。

对 Agent 应用还有一层：模型输出不可靠是常态，未知工具、坏参数、结构错误都属于可预期失败，统一 422 后，上层（未来的 Agent Loop）才能据此决定重试、换工具还是把错误反馈给模型自我修正。

## 小结

第 1 周原理回补完成：uvicorn 管网络、FastAPI 管翻译分发、Pydantic 管数据合同、状态码管错误语义。后续接真实模型时，新增的只是模型调用层，这套接口与校验骨架不变。

## 第 2 周模型选型（W01-T06）

选定：哆啦小站（OpenAI 兼容接口），`base_url = https://open.cdn01.cn/v1`，模型 `deepseek-v4.1-flash-1214`。

最小验证已通过（2026-12-16，经本地网关转发实测）：

- Tool Calling：模型正确请求 `calculator` 工具，参数 `{"expr": "12*8+5"}`，结构可被第 1 周的校验层接收
- 流式输出：正常逐段返回，以 `[DONE]` 结束
- 用量统计：响应含 token usage，可用于成本记录

项目侧配置原则：Key 只放本地 `.env`（`MODEL_BASE_URL`、`MODEL_API_KEY`、`MODEL_NAME`），不进 Git、不发聊天；保留 mock 模式，没 Key 时现有测试仍全绿。
