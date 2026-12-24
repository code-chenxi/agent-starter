# CORS 跨域：让浏览器前端能调你的 API

清单：[阶段1 40-cors](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/cors/

浏览器同源策略默认禁止网页跨域调接口。CORS 是服务端通过响应头**主动放行**指定来源的机制，只影响浏览器，不影响 curl 和后端调用。
FastAPI 用内置 `CORSMiddleware` 配置允许的来源、方法、请求头，预检请求由它自动应答。

## 本节目标

- 能解释同源策略与预检请求
- 会配置 CORSMiddleware 白名单
- 知道带凭证时为什么不能用 *

## 核心要点速览

- **跨域只卡浏览器**：前端页面在 `localhost:5173`、API 在 `localhost:8000`，端口不同即跨域。Postman/curl 不受影响，所以「接口测着好好的、前端就是调不通」多半是 CORS。
- **预检请求 OPTIONS**：带 `Authorization` 头或 JSON 的跨域请求，浏览器先发一个 OPTIONS 预检问服务端许不允许，许可了才发真请求。中间件自动处理预检。
- **allow_origins 写具体域名**：生产环境列白名单如 `["https://example.com"]`。`["*"]` 全放行只适合公开只读 API 或本地开发。
- **带凭据不能用 ***：`allow_credentials=True`（带 Cookie/Authorization）时，`allow_origins` 必须是具体域名，浏览器会拒绝 `*` 与凭据的组合。
- **方法与头也要放行**：`allow_methods`、`allow_headers` 控制预检放行范围；图省事可写 `["*"]`，但要清楚自己在放行什么。
- **响应头默认读不到**：前端 JS 只能读少数简单响应头；要读 `X-Process-Time` 这类自定义头，需 `expose_headers` 显式暴露。
- **CORS 不是安全防线**：它只约束浏览器里的 JS，攻击者用 curl 照样能调。真正的防线是 35–38 节的认证，CORS 只是兼容性配置。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # 前端开发服务器
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Process-Time"],
)

@app.get("/ping")
async def ping():
    return {"pong": True}
```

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

**问**：预检请求用什么方法、带什么信息？

<details><summary>看答案</summary>
OPTIONS，带 Origin 与 Access-Control-Request-Method 等。
</details>

## 2. 同源策略与预检

同源指协议、域名、端口三者全同。跨域请求分两类：简单请求（GET、简单头）直接发，浏览器看响应头决定是否把结果给 JS；非简单请求（带 Authorization、Content-Type 为 JSON 等）先发 OPTIONS 预检，带 `Origin` 和 `Access-Control-Request-Method`，服务端回 `Access-Control-Allow-*` 头表示许可，浏览器才发真请求。理解预检，就理解了为什么后端日志里每个请求前面多一个 OPTIONS。

**问**：allow_origins 匹配要注意什么？

<details><summary>看答案</summary>
逐字匹配协议+域名+端口，不带末尾斜杠。
</details>

## 3. CORSMiddleware 配置逐项看

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Process-Time"],
    max_age=600,
)
```

- `allow_origins`：白名单，逐字匹配含协议和端口，末尾不要带斜杠。
- `allow_credentials`：是否允许带 Cookie/凭据，为 True 时 origins 不能是 `*`。
- `allow_methods/allow_headers`：预检放行的方法和请求头。
- `expose_headers`：允许前端 JS 读取的响应头。
- `max_age`：预检结果缓存秒数，减少 OPTIONS 次数。

**问**：同域部署后还需要 CORS 吗？

<details><summary>看答案</summary>
不需要，CORS 只处理跨域场景。
</details>

## 4. 正则放行与多环境

来源多变时可用 `allow_origin_regex`，如放行所有子域名。但正则写宽了等于全放行，要收紧。更常见的做法是按环境配置：本地开发放行 localhost 几个端口，生产只放行正式域名，配置从环境变量读，不要把开发白名单带上线。

## 5. 常见报错对照

浏览器控制台报 `blocked by CORS policy: No 'Access-Control-Allow-Origin' header`，说明来源不在白名单或中间件没加；报凭据相关错误，多半是 `allow_credentials=True` 配了 `*`；请求发出了但 JS 读不到自定义响应头，是漏了 `expose_headers`。排查时先看预检 OPTIONS 的响应头，比猜代码快。

## 6. 和认证的关系

CORS 放行只代表浏览器愿意把响应交给 JS，不代表请求可信。带 JWT 的跨域请求，预检不带 Authorization（预检本身不认证），真请求才带。认证依赖（38 节）照常校验，两层互不替代：CORS 管兼容，认证管安全。

## 7. 示例验证点

配套示例用 TestClient 模拟浏览器：带白名单 Origin 的预检 OPTIONS 应返回放行头；带陌生 Origin 的预检不应出现放行头；真请求带 Origin 时响应带 `Access-Control-Allow-Origin` 且回显具体域名而非 `*`（因为开了凭据）。

## 8. 常见坑

- 生产环境 `allow_origins=["*"]` 又开凭据，浏览器直接拒绝且配置形同虚设。
- 白名单写成 `localhost:5173` 漏协议、或末尾带斜杠，逐字匹配不上。
- 把 CORS 当安全措施，以为关了跨域就没人能刷接口。
- 前端读不到自定义响应头，忘了 `expose_headers`。

## 9. 落到 agent-starter

agent-starter 联调期的 CORS 配置：白名单只放前端开发地址，`allow_headers` 含 Authorization（JWT 要用），
`expose_headers` 暴露计时头方便前端展示耗时。等 47 节把前端构建产物挂到 FastAPI 同域 serving 后，生产环境可以收紧甚至去掉 CORS 中间件，减少一层配置面。

## 总结

一句话：**CORS 是浏览器拦、服务端声明放行**。源写白名单，带凭证不能用 *，预检请求由中间件自动应答。

## 本章自检

- [ ] 能解释同源策略与预检请求
- [ ] 会配置 CORSMiddleware 白名单
- [ ] 知道带凭证时为什么不能用 *
