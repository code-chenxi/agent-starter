# CORS 跨域：让浏览器前端能调你的 API

清单：[阶段1 40-cors](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/cors/

## 本节目标

- 能解释同源策略与预检请求
- 会配置 CORSMiddleware 白名单
- 知道带凭证时为什么不能用 *

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **跨域只卡浏览器**：前端页面在 `localhost:5173`、API 在 `localhost:8000`，端口不同即跨域。Postman/curl 不受影响，所以「接口测着好好的、前端就是调不通」多半是 CORS。
- **预检请求 OPTIONS**：带 `Authorization` 头或 JSON 的跨域请求，浏览器先发一个 OPTIONS 预检问服务端许不允许，许可了才发真请求。中间件自动处理预检。
- **allow_origins 写具体域名**：生产环境列白名单如 `["https://example.com"]`。`["*"]` 全放行只适合公开只读 API 或本地开发。
- **带凭据不能用 ***：`allow_credentials=True`（带 Cookie/Authorization）时，`allow_origins` 必须是具体域名，浏览器会拒绝 `*` 与凭据的组合。
- **方法与头也要放行**：`allow_methods`、`allow_headers` 控制预检放行范围；图省事可写 `["*"]`，但要清楚自己在放行什么。
- **响应头默认读不到**：前端 JS 只能读少数简单响应头；要读 `X-Process-Time` 这类自定义头，需 `expose_headers` 显式暴露。
- **CORS 不是安全防线**：它只约束浏览器里的 JS，攻击者用 curl 照样能调。真正的防线是 35–38 节的认证，CORS 只是兼容性配置。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

[CORS 或者「跨域资源共享」](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS) 指浏览器中运行的前端拥有与后端通信的 JavaScript 代码，而后端处于与前端不同的「源」的情况。

### 源 { #origin }

源是协议（`http`，`https`）、域（`myapp.com`，`localhost`，`localhost.tiangolo.com`）以及端口（`80`、`443`、`8080`）的组合。

因此，这些都是不同的源：

* `http://localhost`
* `https://localhost`
* `http://localhost:8080`

即使它们都在 `localhost` 中，但是它们使用不同的协议或者端口，所以它们都是不同的「源」。

### 步骤 { #steps }

假设你的浏览器中有一个前端运行在 `http://localhost:8080`，并且它的 JavaScript 正在尝试与运行在 `http://localhost` 的后端通信（因为我们没有指定端口，浏览器会采用默认的端口 `80`）。

然后，浏览器会向 `:80` 的后端发送一个 HTTP `OPTIONS` 请求，如果后端发送适当的 headers 来授权来自这个不同源（`http://localhost:8080`）的通信，那么运行在 `:8080` 的浏览器就会允许前端中的 JavaScript 向 `:80` 的后端发送请求。

为此，`:80` 的后端必须有一个「允许的源」列表。

在这种情况下，它必须包含 `http://localhost:8080`，这样 `:8080` 的前端才能正常工作。

### 通配符 { #wildcards }

也可以使用 `"*"`（一个「通配符」）声明这个列表，表示全部都是允许的。

但这仅允许某些类型的通信，不包括所有涉及凭据的内容：比如 Cookies，以及那些使用 Bearer 令牌的 Authorization 请求头等。

因此，为了一切都能正常工作，最好显式地指定允许的源。

### 使用 `CORSMiddleware` { #use-corsmiddleware }

你可以在 **FastAPI** 应用中使用 `CORSMiddleware` 来配置它。

* 导入 `CORSMiddleware`。
* 创建一个允许的源列表（由字符串组成）。
* 将其作为「中间件」添加到你的 **FastAPI** 应用中。

你也可以指定后端是否允许：

* 凭证（Authorization 请求头、Cookies 等）。
* 特定的 HTTP 方法（`POST`，`PUT`）或者使用通配符 `"*"` 允许所有方法。
* 特定的 HTTP 请求头或者使用通配符 `"*"` 允许所有请求头。

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost.tiangolo.com",
    "https://localhost.tiangolo.com",
    "http://localhost",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```

默认情况下，这个 `CORSMiddleware` 实现所使用的默认参数较为保守，所以你需要显式地启用特定的源、方法或者 headers，以便浏览器能够在跨域上下文中使用它们。

支持以下参数：

* `allow_origins` - 一个允许跨域请求的源列表。例如 `['https://example.org', 'https://www.example.org']`。你可以使用 `['*']` 允许任何源。
* `allow_origin_regex` - 一个正则表达式字符串，匹配的源允许跨域请求。例如 `'https://.*\.example\.org'`。
* `allow_methods` - 一个允许跨域请求的 HTTP 方法列表。默认为 `['GET']`。你可以使用 `['*']` 来允许所有标准方法。
* `allow_headers` - 一个允许跨域请求的 HTTP 请求头列表。默认为 `[]`。你可以使用 `['*']` 允许所有的请求头。`Accept`、`Accept-Language`、`Content-Language` 以及 `Content-Type` 这几个请求头在[简单 CORS 请求](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests)中总是被允许。
* `allow_credentials` - 指示跨域请求支持 cookies。默认是 `False`。

    当 `allow_credentials` 设为 `True` 时，`allow_origins`、`allow_methods` 和 `allow_headers` 都不能设为 `['*']`。它们必须[显式指定](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#credentialed_requests_and_wildcards)。

* `expose_headers` - 指示可以被浏览器访问的响应头。默认为 `[]`。
* `max_age` - 设定浏览器缓存 CORS 响应的最长时间，单位是秒。默认为 `600`。

中间件响应两种特定类型的 HTTP 请求...

#### CORS 预检请求 { #cors-preflight-requests }

这是些带有 `Origin` 和 `Access-Control-Request-Method` 请求头的 `OPTIONS` 请求。

在这种情况下，中间件将拦截传入的请求并进行响应，出于提供信息的目的返回一个使用了适当的 CORS headers 的 `200` 或 `400` 响应。

#### 简单请求 { #simple-requests }

任何带有 `Origin` 请求头的请求。在这种情况下，中间件将像平常一样传递请求，但是在响应中包含适当的 CORS headers。

### 更多信息 { #more-info }

更多关于 <abbr title="Cross-Origin Resource Sharing - 跨域资源共享">CORS</abbr> 的信息，请查看 [Mozilla CORS 文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS)。

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.middleware.cors import CORSMiddleware`。
>
> 出于方便，**FastAPI** 在 `fastapi.middleware` 中为开发者提供了几个中间件。但是大多数可用的中间件都是直接来自 Starlette。
>

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app.add_middleware(<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">CORSMiddleware</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">allow_origins=[&quot;http://localhost:5173&quot;]</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">allow_credentials=True</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;allow_methods=[&quot;GET&quot;, &quot;POST&quot;],<br>
&nbsp;&nbsp;&nbsp;&nbsp;allow_headers=[&quot;Authorization&quot;, &quot;Content-Type&quot;],<br>
)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">CORSMiddleware</b>：官方：跨域是浏览器同源策略，服务端用它声明放行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">allow_origins</b>：白名单写具体源，带凭证时不能用 *</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">allow_credentials</b>：允许带 Cookie/Authorization，此时源和方法头都不能图省事写 *</span></div>
</div>
</div>

## 增补：一问一答

**问**：预检请求用什么方法、带什么信息？

<details><summary>看答案</summary>
OPTIONS，带 Origin 与 Access-Control-Request-Method 等。
</details>

**问**：allow_origins 匹配要注意什么？

<details><summary>看答案</summary>
逐字匹配协议+域名+端口，不带末尾斜杠。
</details>

**问**：同域部署后还需要 CORS 吗？

<details><summary>看答案</summary>
不需要，CORS 只处理跨域场景。
</details>

## 增补：项目对照（agent-starter）

agent-starter 联调期的 CORS 配置：白名单只放前端开发地址，`allow_headers` 含 Authorization（JWT 要用），
`expose_headers` 暴露计时头方便前端展示耗时。等 47 节把前端构建产物挂到 FastAPI 同域 serving 后，生产环境可以收紧甚至去掉 CORS 中间件，减少一层配置面。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**CORS 是浏览器拦、服务端声明放行**。源写白名单，带凭证不能用 *，预检请求由中间件自动应答。

## 本章自检

- [ ] 能解释同源策略与预检请求
- [ ] 会配置 CORSMiddleware 白名单
- [ ] 知道带凭证时为什么不能用 *
