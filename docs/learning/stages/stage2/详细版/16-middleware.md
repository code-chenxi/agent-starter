# 中间件进阶

清单：[阶段2 16-middleware](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/middleware/（MIT 许可）

## 本节目标

- 能写计时中间件
- 说清洋葱顺序
- 知道流式+中间件要实测

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **洋葱模型**：后加的中间件先执行（最外层），顺序写反行为就变
- **BaseHTTPMiddleware 易写**：call_next(request) 前后加逻辑；但流式响应要小心缓冲
- **纯 ASGI 中间件更底层**：直接操作 scope/receive/send，性能好但难写
- **现成中间件优先**：CORS、GZip、TrustedHost 都是官方/Starlette 现成的
- **中间件里别做业务**：鉴权细粒度归依赖，中间件管全站横切
- **异常也要穿过中间件**：计时/日志类中间件用 try/finally 保证记录

</details>

用户指南介绍了如何为应用添加[自定义中间件](https://fastapi.tiangolo.com/zh/.tutorial/middleware/)。

以及如何[使用 `CORSMiddleware` 处理 CORS](https://fastapi.tiangolo.com/zh/.tutorial/cors/)。

本章学习如何使用其它中间件。

### 添加 ASGI 中间件 { #adding-asgi-middlewares }

因为 **FastAPI** 基于 Starlette，且执行 <abbr title="Asynchronous Server Gateway Interface - 异步服务器网关接口">ASGI</abbr> 规范，所以可以使用任意 ASGI 中间件。

中间件不必是专为 FastAPI 或 Starlette 定制的，只要遵循 ASGI 规范即可。

总之，ASGI 中间件是类，并把 ASGI 应用作为第一个参数。

因此，有些第三方 ASGI 中间件的文档推荐以如下方式使用中间件：

```Python
from unicorn import UnicornMiddleware

app = SomeASGIApp()

new_app = UnicornMiddleware(app, some_config="rainbow")
```

但 FastAPI（实际上是 Starlette）提供了一种更简单的方式，能让内部中间件在处理服务器错误的同时，还能让自定义异常处理器正常运作。

为此，要使用 `app.add_middleware()` （与 CORS 中的示例一样）。

```Python
from fastapi import FastAPI
from unicorn import UnicornMiddleware

app = FastAPI()

app.add_middleware(UnicornMiddleware, some_config="rainbow")
```

`app.add_middleware()` 的第一个参数是中间件的类，其它参数则是要传递给中间件的参数。

### 集成中间件 { #integrated-middlewares }

**FastAPI** 为常见用例提供了一些中间件，下面介绍怎么使用这些中间件。

> **注意：技术细节**
>
>
> 以下几个示例中也可以使用 `from starlette.middleware.something import SomethingMiddleware`。
>
> **FastAPI** 在 `fastapi.middleware` 中提供的中间件只是为了方便开发者使用，但绝大多数可用的中间件都直接继承自 Starlette。
>

### `HTTPSRedirectMiddleware` { #httpsredirectmiddleware }

强制所有传入请求必须是 `https` 或 `wss`。

任何传向 `http` 或 `ws` 的请求都会被重定向至安全方案。

```python
from fastapi import FastAPI
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()

app.add_middleware(HTTPSRedirectMiddleware)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```

### `TrustedHostMiddleware` { #trustedhostmiddleware }

强制所有传入请求都必须正确设置 `Host` 请求头，以防 HTTP 主机头攻击。

```python
from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()

app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["example.com", "*.example.com"]
)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```

支持以下参数：

* `allowed_hosts` - 允许的域名（主机名）列表。`*.example.com` 等通配符域名可以匹配子域名。若要允许任意主机名，可使用 `allowed_hosts=["*"]` 或省略此中间件。
* `www_redirect` - 若设置为 `True`，对允许主机的非 www 版本的请求将被重定向到其 www 版本。默认为 `True`。

如果传入的请求没有通过验证，则发送 `400` 响应。

### `GZipMiddleware` { #gzipmiddleware }

处理 `Accept-Encoding` 请求头中包含 `"gzip"` 请求的 GZip 响应。

中间件会处理标准响应与流响应。

```python
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI()

app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)

@app.get("/")
async def main():
    return "somebigcontent"
```

支持以下参数：

* `minimum_size` - 小于该最小字节数的响应不使用 GZip。默认值是 `500`。
* `compresslevel` - GZip 压缩使用的级别，为 1 到 9 的整数。默认为 `9`。值越低压缩越快但文件更大，值越高压缩越慢但文件更小。

### 其它中间件 { #other-middlewares }

还有许多其它 ASGI 中间件。

例如：

* [Uvicorn 的 `ProxyHeadersMiddleware`](https://github.com/Kludex/uvicorn/blob/main/uvicorn/middleware/proxy_headers.py)
* [MessagePack](https://github.com/florimondmanca/msgpack-asgi)

其它可用中间件详见 [Starlette 的中间件文档](https://starlette.dev/middleware/) 及 [ASGI Awesome 列表](https://github.com/florimondmanca/awesome-asgi)。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.middleware(&#x27;http&#x27;)<br>
async def timer(request, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">call_next</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;start = time.perf_counter()<br>
&nbsp;&nbsp;&nbsp;&nbsp;resp = await call_next(request)<br>
&nbsp;&nbsp;&nbsp;&nbsp;resp.headers[&#x27;X-Process-Time&#x27;] = str(time.perf_counter()-start)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return resp
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">BaseHTTPMiddleware 易写</b>：call_next(request) 前后加逻辑；但流式响应要小心缓冲</span></div>
</div>
</div>

## 一问一答

**问**：后加的中间件先跑还是后跑？

<details><summary>看答案</summary>
先跑，它在最外层。
</details>

**问**：流式接口加中间件要注意什么？

<details><summary>看答案</summary>
BaseHTTPMiddleware 可能缓冲，要实测。
</details>

**问**：压缩用哪个现成中间件？

<details><summary>看答案</summary>
GZipMiddleware。
</details>

## 项目对照（agent-starter）

对照 agent-starter：加一个计时中间件回 X-Process-Time；上线开 GZip 压缩 JSON；CORS 已在阶段1 40节。流式 /chat 要验证中间件不把流攒批。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

中间件包住整个应用：请求进来先过它、响应出去再过它。计时、请求 id、压缩、跨域都住在这一层。

- 中间件顺序写反，CORS 预检被拦
- BaseHTTPMiddleware 缓冲流式响应，逐字输出变一坨

## 本章自检

- [ ] 能写计时中间件
- [ ] 说清洋葱顺序
- [ ] 知道流式+中间件要实测
- [ ] 示例 `examples/stage2/16_middleware.py` 能独立跑通并看懂每条断言
