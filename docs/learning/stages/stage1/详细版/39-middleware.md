# 中间件：在每个请求前后插一手（清单 阶段1 39-middleware）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/middleware/ 。配套示例：`examples/stage1/39_middleware.py`，提炼版见 `../提炼版/39-middleware.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

中间件是包在所有路由外面的一层：请求进来先过它，响应出去再过它。计时、日志、加响应头这类**每个接口都要做**的事放这里。
和依赖的区别：依赖是某个路由主动声明的，中间件是全局无条件执行的，连 404 的请求也会经过。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

## 洋葱模型：call_next 是分界线

```python
@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.perf_counter()          # 请求前
    response = await call_next(request)  # 交给内层：其他中间件 + 路由
    response.headers["X-Process-Time"] = str(time.perf_counter() - start)  # 响应后
    return response
```

把每个中间件想成洋葱的一层：请求从外往里穿，响应从里往外穿。`call_next` 不是「下一个路由」，而是「剩下的整条链」。如果请求前直接 `return` 一个响应，内层全部跳过——这叫短路，限流、维护模式常用。

## 类式中间件与 add_middleware

逻辑要复用或带配置时写成类。FastAPI 内置的 CORS、GZip、TrustedHost 都是这样注册的：

```python
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

下一节的 CORS 就是 `add_middleware(CORSMiddleware, ...)`。自己写类时继承 Starlette 的 `BaseHTTPMiddleware` 并实现 `dispatch`，或写纯 ASGI 中间件（直接处理 scope/receive/send）以避开缓冲问题。

## 顺序：后添加的在外层

```python
app.add_middleware(A)   # 内层
app.add_middleware(B)   # 外层，请求先过 B
```

请求顺序 B → A → 路由，响应顺序路由 → A → B。配套示例用两个记录型中间件把顺序打出来验证。实际项目里顺序有讲究：比如请求 ID 注入要在日志中间件外层，日志才能带上 ID；异常处理中间件通常最外层兜底。

## 中间件 vs 依赖：怎么选

| 维度 | 中间件 | 依赖 |
|---|---|---|
| 作用范围 | 全部请求（含 404） | 声明了的路由 |
| 进 OpenAPI 文档 | 否 | 是 |
| 能拿到路由参数 | 否（只有 Request） | 是（已校验的参数） |
| 典型用途 | 计时、日志、CORS、压缩 | 认证、查当前用户、分页参数 |

认证放依赖而不是中间件，正是因为它需要进文档、需要抛带语义的 401、且不是每个接口都要（如 `/health` 公开）。

## 异常在中间件里怎么传播

路由抛 `HTTPException` 时，异常被内层的异常处理层转成响应，中间件的「响应后」代码照常执行，计时头照样加上。但路由抛未捕获的普通异常时，响应是 500，中间件若没 try/finally，计时代码可能被跳过。写中间件时把收尾逻辑放 `finally` 或确保异常路径也走得到。

## 示例验证点

配套示例注册两个中间件：计时头中间件和顺序记录中间件。验证：`/ping` 响应带 `X-Process-Time` 且为正数；顺序记录为后添加者先入后出；访问不存在的路径 404 也带计时头（证明中间件覆盖全部请求）。

## 常见坑

- 以为先添加的中间件先执行，顺序算反导致日志缺请求 ID 等问题。
- 在中间件里做认证，绕过了 OpenAPI 文档和依赖体系，维护困难。
- 用 `BaseHTTPMiddleware` 包流式/SSE 接口，响应被缓冲、客户端迟迟收不到首块。
- 中间件里做同步阻塞操作（大文件读写、同步 HTTP 调用），卡住事件循环拖慢全部请求。

## 落到 agent-starter

agent-starter 的中间件规划：最外层请求 ID + 计时日志（记录路径、状态码、耗时，后续接 token 用量），
CORS 按 40 节配置（前端联调时开）。`/agent` 的流式版本上线后，要验证日志中间件没有缓冲流式响应——这是 43、44 节和本节的交叉点，测试时专门用流式接口回归。

## 本章自检

1. `call_next` 代表什么？
2. 404 请求会经过中间件吗？
3. 认证为什么放依赖不放中间件？

<details><summary>答案</summary>

1. 剩下的整条处理链（内层中间件加路由），不是单个路由。
2. 会，中间件在路由匹配外层。
3. 需要进 OpenAPI、按路由开关、抛语义化 401。

</details>
