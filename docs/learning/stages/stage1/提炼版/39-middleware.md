# 中间件：在每个请求前后插一手（清单 阶段1 39-middleware）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/middleware/ 。配套示例：`examples/stage1/39_middleware.py`，详细版见 `../详细版/39-middleware.md`。

## 一句话理解

中间件是包在所有路由外面的一层：请求进来先过它，响应出去再过它。计时、日志、加响应头这类**每个接口都要做**的事放这里。
和依赖的区别：依赖是某个路由主动声明的，中间件是全局无条件执行的，连 404 的请求也会经过。

## 核心要点

- **洋葱模型**：请求从外层中间件穿到路由，响应再原路穿回。`call_next(request)` 之前是「请求前」，之后是「响应后」。
- **写法一：装饰器**：`@app.middleware("http")` 装饰一个 `async def f(request, call_next)` 函数，最直观，适合简单逻辑。
- **写法二：类**：继承 `BaseHTTPMiddleware` 或写纯 ASGI 中间件类，用 `app.add_middleware(类, 参数...)` 注册，适合可复用、可配置的组件。
- **执行顺序：后加的先跑**：最后添加的中间件在最外层，请求时最先执行、响应时最后执行。顺序敏感时（如先认证再限流）要算清楚。
- **典型用途**：加 `X-Process-Time` 计时头、请求日志、统一响应头、请求 ID 注入。官方示例就是计时头。
- **能改请求也能改响应**：响应后可 `response.headers[...] = ...`；请求前可校验并直接返回响应短路掉路由，但认证更推荐用依赖（能进 OpenAPI 文档）。
- **注意流式响应**：`BaseHTTPMiddleware` 会缓冲响应体，可能破坏流式/SSE 的逐块发送；流式场景用纯 ASGI 中间件或避开这一层。

## 最小例子

```python
import time
from fastapi import FastAPI, Request

app = FastAPI()

@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)          # 路由在这里执行
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    return response

@app.get("/ping")
async def ping():
    return {"pong": True}
```

## 和 agent-starter 的关系

agent-starter 接真实模型后，每次 `/agent` 调用耗时和 token 用量都值得记录。
中间件统一打请求日志（路径、状态码、耗时），不用在每个路由里复制粘贴；排查慢请求时先看 `X-Process-Time`。

## 自测题

1. 中间件和依赖的适用区别是什么？
2. 两个中间件谁先执行？
3. 为什么流式接口要小心 BaseHTTPMiddleware？

<details><summary>答案</summary>

1. 中间件全局无条件执行；依赖由路由声明，可进 OpenAPI，适合认证等按需逻辑。
2. 后添加的在外层，请求时先执行、响应时后执行。
3. 它可能缓冲整个响应体，破坏逐块推送。

</details>
