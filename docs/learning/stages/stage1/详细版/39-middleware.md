# 中间件：在每个请求前后插一手

清单：[阶段1 39-middleware](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/middleware/

中间件是包在所有路由外面的一层：请求进来先过它，响应出去再过它。计时、日志、加响应头这类**每个接口都要做**的事放这里。
和依赖的区别：依赖是某个路由主动声明的，中间件是全局无条件执行的，连 404 的请求也会经过。

## 本节目标

- 能画出中间件洋葱模型并指出 call_next 分界线
- 会写计时/日志类中间件
- 能判断中间件与依赖的适用场景

## 核心要点速览

- **洋葱模型**：请求从外层中间件穿到路由，响应再原路穿回。`call_next(request)` 之前是「请求前」，之后是「响应后」。
- **写法一：装饰器**：`@app.middleware("http")` 装饰一个 `async def f(request, call_next)` 函数，最直观，适合简单逻辑。
- **写法二：类**：继承 `BaseHTTPMiddleware` 或写纯 ASGI 中间件类，用 `app.add_middleware(类, 参数...)` 注册，适合可复用、可配置的组件。
- **执行顺序：后加的先跑**：最后添加的中间件在最外层，请求时最先执行、响应时最后执行。顺序敏感时（如先认证再限流）要算清楚。
- **典型用途**：加 `X-Process-Time` 计时头、请求日志、统一响应头、请求 ID 注入。官方示例就是计时头。
- **能改请求也能改响应**：响应后可 `response.headers[...] = ...`；请求前可校验并直接返回响应短路掉路由，但认证更推荐用依赖（能进 OpenAPI 文档）。
- **注意流式响应**：`BaseHTTPMiddleware` 会缓冲响应体，可能破坏流式/SSE 的逐块发送；流式场景用纯 ASGI 中间件或避开这一层。

## 1. 代码骨架（与配套示例对应）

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">@app.middleware(&quot;http&quot;)</span><br>
async def add_process_time_header(request: Request,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;call_next):<br>
&nbsp;&nbsp;&nbsp;&nbsp;start_time = time.perf_counter()<br>
&nbsp;&nbsp;&nbsp;&nbsp;response = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">await call_next(request)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;process_time = time.perf_counter() - start_time<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">response.headers[&quot;X-Process-Time&quot;]</span> = str(process_time)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return response
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">中间件</b>：官方：每个请求前后都执行的函数，洋葱模型一层</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">call_next</b>：分界线：之前是请求进来、之后是响应出去</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">改响应头</b>：计时、日志、统一头都适合放中间件，约等于 Servlet Filter</span></div>
</div>
</div>

**问**：`call_next` 代表什么？

<details><summary>看答案</summary>
剩下的整条处理链（内层中间件加路由），不是单个路由。
</details>

## 2. 洋葱模型：call_next 是分界线

```python
@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.perf_counter()          # 请求前
    response = await call_next(request)  # 交给内层：其他中间件 + 路由
    response.headers["X-Process-Time"] = str(time.perf_counter() - start)  # 响应后
    return response
```

把每个中间件想成洋葱的一层：请求从外往里穿，响应从里往外穿。`call_next` 不是「下一个路由」，而是「剩下的整条链」。如果请求前直接 `return` 一个响应，内层全部跳过——这叫短路，限流、维护模式常用。

**问**：404 请求会经过中间件吗？

<details><summary>看答案</summary>
会，中间件在路由匹配外层。
</details>

## 3. 类式中间件与 add_middleware

逻辑要复用或带配置时写成类。FastAPI 内置的 CORS、GZip、TrustedHost 都是这样注册的：

```python
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

下一节的 CORS 就是 `add_middleware(CORSMiddleware, ...)`。自己写类时继承 Starlette 的 `BaseHTTPMiddleware` 并实现 `dispatch`，或写纯 ASGI 中间件（直接处理 scope/receive/send）以避开缓冲问题。

**问**：认证为什么放依赖不放中间件？

<details><summary>看答案</summary>
需要进 OpenAPI、按路由开关、抛语义化 401。
</details>

## 4. 顺序：后添加的在外层

```python
app.add_middleware(A)   # 内层
app.add_middleware(B)   # 外层，请求先过 B
```

请求顺序 B → A → 路由，响应顺序路由 → A → B。配套示例用两个记录型中间件把顺序打出来验证。实际项目里顺序有讲究：比如请求 ID 注入要在日志中间件外层，日志才能带上 ID；异常处理中间件通常最外层兜底。

## 5. 中间件 vs 依赖：怎么选

| 维度 | 中间件 | 依赖 |
|---|---|---|
| 作用范围 | 全部请求（含 404） | 声明了的路由 |
| 进 OpenAPI 文档 | 否 | 是 |
| 能拿到路由参数 | 否（只有 Request） | 是（已校验的参数） |
| 典型用途 | 计时、日志、CORS、压缩 | 认证、查当前用户、分页参数 |

认证放依赖而不是中间件，正是因为它需要进文档、需要抛带语义的 401、且不是每个接口都要（如 `/health` 公开）。

## 6. 异常在中间件里怎么传播

路由抛 `HTTPException` 时，异常被内层的异常处理层转成响应，中间件的「响应后」代码照常执行，计时头照样加上。但路由抛未捕获的普通异常时，响应是 500，中间件若没 try/finally，计时代码可能被跳过。写中间件时把收尾逻辑放 `finally` 或确保异常路径也走得到。

## 7. 示例验证点

配套示例注册两个中间件：计时头中间件和顺序记录中间件。验证：`/ping` 响应带 `X-Process-Time` 且为正数；顺序记录为后添加者先入后出；访问不存在的路径 404 也带计时头（证明中间件覆盖全部请求）。

## 8. 常见坑

- 以为先添加的中间件先执行，顺序算反导致日志缺请求 ID 等问题。
- 在中间件里做认证，绕过了 OpenAPI 文档和依赖体系，维护困难。
- 用 `BaseHTTPMiddleware` 包流式/SSE 接口，响应被缓冲、客户端迟迟收不到首块。
- 中间件里做同步阻塞操作（大文件读写、同步 HTTP 调用），卡住事件循环拖慢全部请求。

## 9. 落到 agent-starter

agent-starter 的中间件规划：最外层请求 ID + 计时日志（记录路径、状态码、耗时，后续接 token 用量），
CORS 按 40 节配置（前端联调时开）。`/agent` 的流式版本上线后，要验证日志中间件没有缓冲流式响应——这是 43、44 节和本节的交叉点，测试时专门用流式接口回归。

## 总结

一句话：**中间件是洋葱模型，call_next 是进出分界线**。后添加的在外层；能用依赖解决的别上中间件。

## 本章自检

- [ ] 能画出中间件洋葱模型并指出 call_next 分界线
- [ ] 会写计时/日志类中间件
- [ ] 能判断中间件与依赖的适用场景
