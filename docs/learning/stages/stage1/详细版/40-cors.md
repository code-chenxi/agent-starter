# CORS 跨域：让浏览器前端能调你的 API（清单 阶段1 40-cors）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/cors/ 。配套示例：`examples/stage1/40_cors.py`，提炼版见 `../提炼版/40-cors.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

浏览器同源策略默认禁止网页跨域调接口。CORS 是服务端通过响应头**主动放行**指定来源的机制，只影响浏览器，不影响 curl 和后端调用。
FastAPI 用内置 `CORSMiddleware` 配置允许的来源、方法、请求头，预检请求由它自动应答。

## 代码骨架（与配套示例对应）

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

## 同源策略与预检

同源指协议、域名、端口三者全同。跨域请求分两类：简单请求（GET、简单头）直接发，浏览器看响应头决定是否把结果给 JS；非简单请求（带 Authorization、Content-Type 为 JSON 等）先发 OPTIONS 预检，带 `Origin` 和 `Access-Control-Request-Method`，服务端回 `Access-Control-Allow-*` 头表示许可，浏览器才发真请求。理解预检，就理解了为什么后端日志里每个请求前面多一个 OPTIONS。

## CORSMiddleware 配置逐项看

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

## 正则放行与多环境

来源多变时可用 `allow_origin_regex`，如放行所有子域名。但正则写宽了等于全放行，要收紧。更常见的做法是按环境配置：本地开发放行 localhost 几个端口，生产只放行正式域名，配置从环境变量读，不要把开发白名单带上线。

## 常见报错对照

浏览器控制台报 `blocked by CORS policy: No 'Access-Control-Allow-Origin' header`，说明来源不在白名单或中间件没加；报凭据相关错误，多半是 `allow_credentials=True` 配了 `*`；请求发出了但 JS 读不到自定义响应头，是漏了 `expose_headers`。排查时先看预检 OPTIONS 的响应头，比猜代码快。

## 和认证的关系

CORS 放行只代表浏览器愿意把响应交给 JS，不代表请求可信。带 JWT 的跨域请求，预检不带 Authorization（预检本身不认证），真请求才带。认证依赖（38 节）照常校验，两层互不替代：CORS 管兼容，认证管安全。

## 示例验证点

配套示例用 TestClient 模拟浏览器：带白名单 Origin 的预检 OPTIONS 应返回放行头；带陌生 Origin 的预检不应出现放行头；真请求带 Origin 时响应带 `Access-Control-Allow-Origin` 且回显具体域名而非 `*`（因为开了凭据）。

## 常见坑

- 生产环境 `allow_origins=["*"]` 又开凭据，浏览器直接拒绝且配置形同虚设。
- 白名单写成 `localhost:5173` 漏协议、或末尾带斜杠，逐字匹配不上。
- 把 CORS 当安全措施，以为关了跨域就没人能刷接口。
- 前端读不到自定义响应头，忘了 `expose_headers`。

## 落到 agent-starter

agent-starter 联调期的 CORS 配置：白名单只放前端开发地址，`allow_headers` 含 Authorization（JWT 要用），
`expose_headers` 暴露计时头方便前端展示耗时。等 47 节把前端构建产物挂到 FastAPI 同域 serving 后，生产环境可以收紧甚至去掉 CORS 中间件，减少一层配置面。

## 本章自检

1. 预检请求用什么方法、带什么信息？
2. allow_origins 匹配要注意什么？
3. 同域部署后还需要 CORS 吗？

<details><summary>答案</summary>

1. OPTIONS，带 Origin 与 Access-Control-Request-Method 等。
2. 逐字匹配协议+域名+端口，不带末尾斜杠。
3. 不需要，CORS 只处理跨域场景。

</details>
