# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/16-middleware/main.py
"""阶段 2 / 16-middleware：中间件进阶。

FastAPI 基于 Starlette、遵循 ASGI，所以任意 ASGI 中间件都能挂：
用 app.add_middleware(中间件类, 配置...) 添加，第一参数是类本身，
其余参数透传给中间件的构造器。
本节三个内置中间件互相冲突（强制 HTTPS、限制 Host、压缩），
这里把前两个挂成子应用单独演示，主应用只挂 GZip，保证本地能正常访问。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/16-middleware/main.py`
"""

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# 这些中间件本体来自 Starlette，fastapi.middleware 只是转手提供，
# 写 from starlette.middleware.xxx import ... 是同一批类。

app = FastAPI()


# ---------- 任意 ASGI 中间件 ----------


# 文档里假想的第三方中间件 UnicornMiddleware 这里手写一个最小版：
# ASGI 中间件就是一个类，构造器第一参数收内层应用，
# __call__ 收到 scope/receive/send 后决定怎么加工再往下传。
class UnicornMiddleware:
    def __init__(self, app, some_config: str = "rainbow"):
        self.app = app
        self.some_config = some_config

    async def __call__(self, scope, receive, send):
        # 只加工普通 HTTP 响应：发出响应头时多塞一个标记头。
        async def send_with_header(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append(
                    (b"x-unicorn-config", self.some_config.encode("latin-1"))
                )
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_header)


# 推荐用 add_middleware 挂，而不是自己写 new_app = UnicornMiddleware(app)：
# 前者能让框架的服务器错误处理和自定义异常处理器正常工作。
app.add_middleware(UnicornMiddleware, some_config="rainbow")


# ---------- GZipMiddleware：压缩响应 ----------

# 客户端请求头 Accept-Encoding 带 gzip 时压缩响应，流式响应也处理。
# minimum_size：小于这个字节数不压（默认 500），小响应压了反而更慢；
# compresslevel：1~9，默认 9，越低越快但文件越大。
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)


@app.get("/")
async def main():
    # 响应太小，不到 minimum_size，不会被压缩。
    return {"message": "Hello World"}


@app.get("/big")
async def read_big():
    # 造一份超过 1000 字节的响应，带 Accept-Encoding: gzip 访问
    # 就能看到 Content-Encoding: gzip。
    return "somebigcontent" * 200


# ---------- HTTPSRedirectMiddleware：强制 HTTPS ----------

# 挂到主应用上会把所有 http 请求重定向到 https，本地 http 调试就没法用了，
# 所以单独建一个子应用挂在 /https-only 下演示：
# 访问 http://127.0.0.1:8000/https-only/ 会被 307 跳到 https 版本。
https_app = FastAPI()
https_app.add_middleware(HTTPSRedirectMiddleware)


@https_app.get("/")
async def https_main():
    return {"message": "Hello World"}


app.mount("/https-only", https_app)


# ---------- TrustedHostMiddleware：校验 Host 头 ----------

# 只放行 allowed_hosts 里的主机名，*.example.com 匹配任意子域名，
# 防的是伪造 Host 头的主机头攻击；校验不过直接回 400。
# www_redirect 默认 True：开启时非 www 主机可能被跳到 www 版本。
# 同样单独挂子应用演示：本地用 127.0.0.1 访问 /trusted-host/ 会吃 400，
# 把请求 Host 改成 example.com 才能通过。
trusted_app = FastAPI()
trusted_app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["example.com", "*.example.com"]
)


@trusted_app.get("/")
async def trusted_main():
    return {"message": "Hello World"}


app.mount("/trusted-host", trusted_app)

# 其它常见 ASGI 中间件还有 Uvicorn 的 ProxyHeadersMiddleware
#（下一节 18-behind-a-proxy 会用到）等，挂法都一样。
