# CORS 跨域：让浏览器前端能调你的 API（清单 阶段1 40-cors）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/cors/ 。配套示例：`examples/stage1/40_cors.py`，详细版见 `../详细版/40-cors.md`。

## 一句话理解

浏览器同源策略默认禁止网页跨域调接口。CORS 是服务端通过响应头**主动放行**指定来源的机制，只影响浏览器，不影响 curl 和后端调用。
FastAPI 用内置 `CORSMiddleware` 配置允许的来源、方法、请求头，预检请求由它自动应答。

## 核心要点

- **跨域只卡浏览器**：前端页面在 `localhost:5173`、API 在 `localhost:8000`，端口不同即跨域。Postman/curl 不受影响，所以「接口测着好好的、前端就是调不通」多半是 CORS。
- **预检请求 OPTIONS**：带 `Authorization` 头或 JSON 的跨域请求，浏览器先发一个 OPTIONS 预检问服务端许不允许，许可了才发真请求。中间件自动处理预检。
- **allow_origins 写具体域名**：生产环境列白名单如 `["https://example.com"]`。`["*"]` 全放行只适合公开只读 API 或本地开发。
- **带凭据不能用 ***：`allow_credentials=True`（带 Cookie/Authorization）时，`allow_origins` 必须是具体域名，浏览器会拒绝 `*` 与凭据的组合。
- **方法与头也要放行**：`allow_methods`、`allow_headers` 控制预检放行范围；图省事可写 `["*"]`，但要清楚自己在放行什么。
- **响应头默认读不到**：前端 JS 只能读少数简单响应头；要读 `X-Process-Time` 这类自定义头，需 `expose_headers` 显式暴露。
- **CORS 不是安全防线**：它只约束浏览器里的 JS，攻击者用 curl 照样能调。真正的防线是 35–38 节的认证，CORS 只是兼容性配置。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 将来配一个网页聊天界面时，前端开发服务器（Vite 默认 5173）和 API（8000）必然跨域。
联调期把 `http://localhost:5173` 加进白名单即可；部署同域后（47 节把前端挂进 FastAPI）CORS 问题自然消失。

## 自测题

1. curl 能调通、浏览器调不通，最可能是什么？
2. allow_credentials=True 时 allow_origins 能写 * 吗？
3. CORS 能防住攻击者刷接口吗？

<details><summary>答案</summary>

1. CORS 未放行前端来源，预检被拒。
2. 不能，浏览器拒绝该组合，必须写具体域名。
3. 不能，它只约束浏览器 JS，防刷靠认证与限流。

</details>
