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

## 待补章节

- 第 2 节：装饰器与路由——`@app.post` 到底登记了什么
- 第 3 节：Pydantic 校验——`AgentRequest` 和 `ToolCall` 如何工作
- 第 4 节：错误处理——为什么用 422 + `detail`，和 500 的区别
