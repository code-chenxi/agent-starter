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

## 最小示例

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

## 增补：一问一答（自测题）

1. 中间件和依赖的适用区别是什么？
   <details><summary>看答案</summary>
   中间件全局无条件执行；依赖由路由声明，可进 OpenAPI，适合认证等按需逻辑。
   </details>
2. 两个中间件谁先执行？
   <details><summary>看答案</summary>
   后添加的在外层，请求时先执行、响应时后执行。
   </details>
3. 为什么流式接口要小心 BaseHTTPMiddleware？
   <details><summary>看答案</summary>
   它可能缓冲整个响应体，破坏逐块推送。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**中间件是洋葱模型，call_next 是进出分界线**。后添加的在外层；能用依赖解决的别上中间件。
