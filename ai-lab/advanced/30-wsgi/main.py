# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/30-wsgi/main.py
"""阶段 2 / 30-wsgi：把老的 WSGI 应用挂到 FastAPI 下面。

思路是分工：某个子路径（这里是 /v1）交给 WSGI 应用处理，
其余路径仍归 FastAPI。WSGI 是同步的老接口、ASGI 是异步的新接口，
中间需要一层适配器把两种调用方式翻译给对方。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/30-wsgi/main.py`
然后访问 /v1/?name=Tom 看 WSGI 侧响应，访问 /v2 看 FastAPI 侧响应。
"""

import html
import io
import sys
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server
from wsgiref.validate import validator

from fastapi import FastAPI

# 真实项目里这一步用现成包：先 `uv add a2wsgi`，
# 再 `from a2wsgi import WSGIMiddleware` 包装 Flask/Django 等应用。
# （早年推荐的 fastapi.middleware.wsgi 里的同名类已经弃用，不要再用。）
# 本练习不加新依赖、环境里也没有 Flask，所以下面用标准库手写一个
# 最小 WSGI 应用，再手写一个同名适配器，接口用法与 a2wsgi 版保持一致。


def wsgi_app(environ, start_response):
    """最小 WSGI 应用：对应文档里 Flask 的那个根路由。

    WSGI 约定就是这样一个普通函数：environ 是请求信息的字典，
    start_response 用来报状态码和响应头，最后 return 一串 bytes。
    """
    # 挂载后 PATH_INFO 是去掉 /v1 前缀剩下的部分，根路径时是 "/"。
    if environ.get("PATH_INFO", "/") not in ("", "/"):
        start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
        return [b"Not Found"]
    # 查询串在 QUERY_STRING 里，自己解析；取不到 name 就用默认值。
    # 输出前先转义，避免把用户输入原样塞进页面（Flask 里 escape 干的是同一件事）。
    name = parse_qs(environ.get("QUERY_STRING", "")).get("name", ["World"])[0]
    body = f"Hello, {html.escape(name)} from WSGI!".encode("utf-8")
    start_response(
        "200 OK",
        [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(body)))],
    )
    return [body]


# wsgiref.validate 的校验器会在开发期检查 WSGI 应用是否守规矩，
# 比如响应头格式对不对；正式部署一般不套它。
checked_wsgi_app = validator(wsgi_app)


class WSGIMiddleware:
    """手写的最小 WSGI→ASGI 适配器，替代 a2wsgi 的同名类。

    它本身是一个 ASGI 应用（可被 mount），内部把 ASGI 的 scope/消息
    拼成 WSGI 的 environ，调用同步的 WSGI 函数，再把结果发回去。
    真实项目请直接用 a2wsgi，它还处理了流式、线程池等细节。
    """

    def __init__(self, wsgi_application):
        self.wsgi_application = wsgi_application

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            # 本练习只处理普通 HTTP 请求，WebSocket 等直接拒绝。
            await send({"type": "http.response.start", "status": 404, "headers": []})
            await send({"type": "http.response.body", "body": b""})
            return

        # 先把请求体收齐，WSGI 侧习惯从 wsgi.input 这个文件对象里读。
        body = b""
        while True:
            message = await receive()
            body += message.get("body", b"")
            if not message.get("more_body"):
                break

        # 按 WSGI 规范组装 environ：请求头变成 HTTP_ 前缀的大写键，
        # Content-Type / Content-Length 是两个例外，不加前缀。
        environ = {
            "REQUEST_METHOD": scope["method"],
            "SCRIPT_NAME": scope.get("root_path", ""),
            "PATH_INFO": scope["path"][len(scope.get("root_path", "")):] or "/",
            "QUERY_STRING": scope.get("query_string", b"").decode("latin-1"),
            "SERVER_NAME": (scope.get("server") or ("localhost", 80))[0],
            "SERVER_PORT": str((scope.get("server") or ("localhost", 80))[1]),
            "SERVER_PROTOCOL": f"HTTP/{scope.get('http_version', '1.1')}",
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": scope.get("scheme", "http"),
            "wsgi.input": io.BytesIO(body),
            "wsgi.errors": sys.stderr,
            "wsgi.multithread": False,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
        }
        for raw_name, raw_value in scope.get("headers", []):
            name = raw_name.decode("latin-1").upper().replace("-", "_")
            value = raw_value.decode("latin-1")
            if name in ("CONTENT_TYPE", "CONTENT_LENGTH"):
                environ[name] = value
            else:
                environ[f"HTTP_{name}"] = value

        # WSGI 应用通过 start_response 报状态和头，也可以用它返回的
        # write 回调分段写正文；这里把两种方式的输出都收集起来。
        status_holder = {}
        written = []

        def start_response(status, headers, exc_info=None):
            status_holder["status"] = int(status.split(" ", 1)[0])
            status_holder["headers"] = headers
            return written.append

        result = self.wsgi_application(environ, start_response)
        try:
            chunks = written + list(result)
        finally:
            if hasattr(result, "close"):
                result.close()
        response_body = b"".join(chunks)

        headers = [
            (name.lower().encode("latin-1"), value.encode("latin-1"))
            for name, value in status_holder.get("headers", [])
        ]
        if not any(name == b"content-length" for name, _ in headers):
            headers.append((b"content-length", str(len(response_body)).encode()))
        await send(
            {"type": "http.response.start", "status": status_holder.get("status", 200), "headers": headers}
        )
        await send({"type": "http.response.body", "body": response_body})


app = FastAPI()


# FastAPI 自己负责的路径，和文档里一样放在 /v2。
@app.get("/v2")
def read_main():
    return {"message": "Hello World"}


# 把包装好的 WSGI 应用挂到 /v1：凡是 /v1/ 开头的请求都转交给它，
# 它看到的 PATH_INFO 已经去掉了 /v1 前缀。
app.mount("/v1", WSGIMiddleware(checked_wsgi_app))


if __name__ == "__main__":
    # 也可以脱离 FastAPI，单独用标准库 wsgiref 的服务器跑这个 WSGI 应用：
    # 直接 `python main.py` 后访问 http://127.0.0.1:8001/?name=Tom
    with make_server("127.0.0.1", 8001, checked_wsgi_app) as server:
        print("WSGI only: http://127.0.0.1:8001/")
        server.serve_forever()
