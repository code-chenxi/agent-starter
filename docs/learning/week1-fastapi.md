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

## 待补章节

- 第 3 节：Pydantic 校验——`AgentRequest` 和 `ToolCall` 如何工作
- 第 4 节：错误处理——为什么用 422 + `detail`，和 500 的区别
