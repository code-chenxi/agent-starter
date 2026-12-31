# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/18-behind-a-proxy/main.py
"""阶段 2 / 18-behind-a-proxy：反向代理之后。

应用前面挡着 Traefik/Nginx 这类代理时要处理两件事：
1. 转发头：代理用 X-Forwarded-For/Proto/Host 告诉服务器原始请求长什么样，
   服务器默认不信任这些头，要用 --forwarded-allow-ips 指定可信来源；
2. 路径前缀：代理把应用挂在 /api/v1 下并剥掉前缀再转发时，
   要用 --root-path /api/v1 告诉应用它对外其实在哪个前缀下，
   否则文档 UI 会去错的地方找 openapi.json。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/18-behind-a-proxy/main.py`
模拟代理部署则用：
`uv run fastapi run advanced/18-behind-a-proxy/main.py --forwarded-allow-ips="*" --root-path /api/v1`
"""

from fastapi import FastAPI, Request
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

# servers 声明额外的备选地址（预发布/生产），文档 UI 里可切换着调；
# 若同时存在 root_path，框架会把 root_path 对应的 server 插到列表最前面。
app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
)

# 转发头的处理通常交给服务器：启动时加 --forwarded-allow-ips="*"
# 表示信任所有来源的 X-Forwarded-* 头（只有代理能直连服务器时才敢这么开，
# 否则任何人都能伪造这些头）。更稳妥是只填代理的 IP。
# 这里等价地手动挂上 Uvicorn 的 ProxyHeadersMiddleware 做演示，
# 两者选一即可，别叠加。trusted_hosts="*" 对应 --forwarded-allow-ips="*"。
app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")


# 代理场景下的经典例子：客户端访问 /items（少个斜杠）会被重定向到 /items/；
# 若转发头没被信任，重定向可能错成 http://localhost:8000/items/，
# 信任之后才能正确生成 https://mysuperapp.com/items/ 这类对外地址。
@app.get("/items/")
def read_items():
    return ["plumbus", "portal gun"]


# root_path 是 ASGI scope 里的字段，记录“对外前缀”；
# 代码里声明的路径不用带前缀，框架靠它生成文档和链接。
# 注意：旧版本能在 FastAPI(root_path="/api/v1") 里配，现已弃用，
# 请改用启动参数 --root-path /api/v1。
@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}


# 把代理相关的原始信息摊开看：带上 X-Forwarded-Proto: https、
# X-Forwarded-Host、X-Forwarded-For 等头访问，就能看到
# scheme/client 被中间件按转发头改写成了原始请求的样子。
@app.get("/proxy-info")
def read_proxy_info(request: Request):
    return {
        "root_path": request.scope.get("root_path"),
        "scheme": request.url.scheme,
        "host": request.url.netloc,
        "client_host": request.client.host if request.client else None,
        "x_forwarded_for": request.headers.get("x-forwarded-for"),
        "x_forwarded_proto": request.headers.get("x-forwarded-proto"),
        "x_forwarded_host": request.headers.get("x-forwarded-host"),
    }


# ---------- 变体：不要自动生成的 root_path server ----------

# 默认框架会把 root_path 变成 OpenAPI servers 里的第一项；
# 不想要就传 root_path_in_servers=False。
# 这里把这个变体挂成子应用共存，访问 /no-auto-server/docs 对比文档差异。
app_no_auto_server = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
    root_path_in_servers=False,
)


@app_no_auto_server.get("/app")
def read_main_no_auto_server(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}


app.mount("/no-auto-server", app_no_auto_server)


# ---------- 挂载子应用 ----------

# 在带 root_path 的代理后面挂子应用不用特殊处理，
# 框架内部同样靠 root_path 传递前缀，直接挂即可。
subapi = FastAPI()


@subapi.get("/sub")
def read_sub(request: Request):
    return {"message": "Hello World from sub API", "root_path": request.scope.get("root_path")}


app.mount("/subapi", subapi)

# ---------- 本地用 Traefik 复现（部署配置，仅注释） ----------
#
# traefik.toml（监听 9999，避免用 80 需要管理员权限）：
#   [entryPoints]
#     [entryPoints.http]
#       address = ":9999"
#   [providers]
#     [providers.file]
#       filename = "routes.toml"
#
# routes.toml（把 /api/v1 前缀剥掉再转发给 8000 端口的应用）：
#   [http]
#     [http.middlewares]
#       [http.middlewares.api-stripprefix.stripPrefix]
#         prefixes = ["/api/v1"]
#     [http.routers]
#       [http.routers.app-http]
#         entryPoints = ["http"]
#         service = "app"
#         rule = "PathPrefix(`/api/v1`)"
#         middlewares = ["api-stripprefix"]
#     [http.services]
#       [http.services.app]
#         [http.services.app.loadBalancer]
#           [[http.services.app.loadBalancer.servers]]
#             url = "http://127.0.0.1:8000"
#
# 启动顺序：先 ./traefik --configFile=traefik.toml，
# 再 uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1。
# 然后 http://127.0.0.1:9999/api/v1/app 与直连 8000 的 /app 返回相同，
# 且 root_path 都是 /api/v1；文档要走代理的 /api/v1/docs 才能正常加载，
# 直连 /docs 会因为找错 openapi.json 位置而打不开——这正是预期行为。
# 另外注意：不是所有代理都剥前缀；不剥时请求路径原样到达服务器，
# 应用路由就得自己带上 /api/v1 前缀，也就不需要 root_path 了。
