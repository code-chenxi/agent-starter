# 中间件：在每个请求前后插一手

清单：[阶段1 39-middleware](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/middleware/

## 本节目标

- 能画出中间件洋葱模型并指出 call_next 分界线
- 会写计时/日志类中间件
- 能判断中间件与依赖的适用场景

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **洋葱模型**：请求从外层中间件穿到路由，响应再原路穿回。`call_next(request)` 之前是「请求前」，之后是「响应后」。
- **写法一：装饰器**：`@app.middleware("http")` 装饰一个 `async def f(request, call_next)` 函数，最直观，适合简单逻辑。
- **写法二：类**：继承 `BaseHTTPMiddleware` 或写纯 ASGI 中间件类，用 `app.add_middleware(类, 参数...)` 注册，适合可复用、可配置的组件。
- **执行顺序：后加的先跑**：最后添加的中间件在最外层，请求时最先执行、响应时最后执行。顺序敏感时（如先认证再限流）要算清楚。
- **典型用途**：加 `X-Process-Time` 计时头、请求日志、统一响应头、请求 ID 注入。官方示例就是计时头。
- **能改请求也能改响应**：响应后可 `response.headers[...] = ...`；请求前可校验并直接返回响应短路掉路由，但认证更推荐用依赖（能进 OpenAPI 文档）。
- **注意流式响应**：`BaseHTTPMiddleware` 会缓冲响应体，可能破坏流式/SSE 的逐块发送；流式场景用纯 ASGI 中间件或避开这一层。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以向 **FastAPI** 应用添加中间件。

“中间件”是一个函数，它会在每个特定的*路径操作*处理每个**请求**之前运行，也会在返回每个**响应**之前运行。

* 它接收你的应用的每一个**请求**。
* 然后它可以对这个**请求**做一些事情或者执行任何需要的代码。
* 然后它将这个**请求**传递给应用程序的其他部分（某个*路径操作*）处理。
* 之后它获取应用程序生成的**响应**（由某个*路径操作*产生）。
* 它可以对该**响应**做一些事情或者执行任何需要的代码。
* 然后它返回这个**响应**。

> **注意：技术细节**
>
>
> 如果你有使用 `yield` 的依赖，依赖中的退出代码会在中间件之后运行。
>
> 如果有任何后台任务（会在[后台任务](https://fastapi.tiangolo.com/zh/tutorial/background-tasks/)一节中介绍，你稍后会看到），它们会在所有中间件之后运行。
>

### 创建中间件 { #create-a-middleware }

要创建中间件，你可以在函数的顶部使用装饰器 `@app.middleware("http")`。

中间件函数会接收：

* `request`。
* 一个函数 `call_next`，它会把 `request` 作为参数接收。
    * 这个函数会把 `request` 传递给相应的*路径操作*。
    * 然后它返回由相应*路径操作*生成的 `response`。
* 在返回之前，你可以进一步修改 `response`。

```python
import time

from fastapi import FastAPI, Request

app = FastAPI()

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response
```

> **提示：提示**
>
>
> 请记住可以[使用 `X-` 前缀](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers)添加专有自定义请求头。
>
> 但是如果你有希望让浏览器中的客户端可见的自定义请求头，你需要把它们加到你的 CORS 配置（[CORS（跨域资源共享）](https://fastapi.tiangolo.com/zh/tutorial/cors/)）的 `expose_headers` 参数中，参见 [Starlette 的 CORS 文档](https://starlette.dev/middleware/#corsmiddleware)。
>

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.requests import Request`。
>
> **FastAPI** 为了开发者方便提供了该对象，但它直接来自 Starlette。
>

#### 在 `response` 之前与之后 { #before-and-after-the-response }

你可以在任何*路径操作*接收 `request` 之前，添加要与该 `request` 一起运行的代码。

也可以在生成 `response` 之后、返回之前添加代码。

例如，你可以添加一个自定义请求头 `X-Process-Time`，其值为处理请求并生成响应所花费的秒数：

```python
import time

from fastapi import FastAPI, Request

app = FastAPI()

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response
```

> **提示：提示**
>
>
> 这里我们使用 [`time.perf_counter()`](https://docs.python.org/3/library/time.html#time.perf_counter) 而不是 `time.time()`，因为在这类场景中它可能更精确。🤓
>

### 多个中间件的执行顺序 { #multiple-middleware-execution-order }

当你使用 `@app.middleware()` 装饰器或 `app.add_middleware()` 方法添加多个中间件时，每个新中间件都会包裹应用，形成一个栈。最后添加的中间件是“最外层”的，最先添加的是“最内层”的。

在请求路径上，最外层的中间件先运行。

在响应路径上，它最后运行。

例如：

```Python
app.add_middleware(MiddlewareA)
app.add_middleware(MiddlewareB)
```

这会产生如下执行顺序：

* **请求**：MiddlewareB → MiddlewareA → 路由

* **响应**：路由 → MiddlewareA → MiddlewareB

这种栈式行为确保中间件按可预测且可控的顺序执行。

### 其他中间件 { #other-middlewares }

你可以稍后在[高级用户指南：高级中间件](https://fastapi.tiangolo.com/zh/tutorial/.advanced/middleware/)中阅读更多关于其他中间件的内容。

你将在下一节中了解如何使用中间件处理 <abbr title="Cross-Origin Resource Sharing - 跨域资源共享">CORS</abbr>。

## 增补：标注图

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

## 增补：一问一答

**问**：`call_next` 代表什么？

<details><summary>看答案</summary>
剩下的整条处理链（内层中间件加路由），不是单个路由。
</details>

**问**：404 请求会经过中间件吗？

<details><summary>看答案</summary>
会，中间件在路由匹配外层。
</details>

**问**：认证为什么放依赖不放中间件？

<details><summary>看答案</summary>
需要进 OpenAPI、按路由开关、抛语义化 401。
</details>

## 增补：项目对照（agent-starter）

agent-starter 的中间件规划：最外层请求 ID + 计时日志（记录路径、状态码、耗时，后续接 token 用量），
CORS 按 40 节配置（前端联调时开）。`/agent` 的流式版本上线后，要验证日志中间件没有缓冲流式响应——这是 43、44 节和本节的交叉点，测试时专门用流式接口回归。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**中间件是洋葱模型，call_next 是进出分界线**。后添加的在外层；能用依赖解决的别上中间件。

## 本章自检

- [ ] 能画出中间件洋葱模型并指出 call_next 分界线
- [ ] 会写计时/日志类中间件
- [ ] 能判断中间件与依赖的适用场景
