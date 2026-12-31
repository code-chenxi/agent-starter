# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/14-using-request-directly/main.py
"""阶段 2 / 14-using-request-directly：直接使用 Request 对象。

把参数类型声明为 Request，FastAPI 就把原始请求对象递进来，
可以拿客户端地址等没法用普通参数声明的信息。
代价是：直接从 Request 里掏的数据不经校验、转换，也不进文档；
同函数里正常声明的参数则照常校验、转换、进文档。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/14-using-request-directly/main.py`
"""

from fastapi import FastAPI, Request

# Request 本体来自 Starlette，FastAPI 只是转手提供；
# 写 from starlette.requests import Request 也是同一个类。

app = FastAPI()


# item_id 是正常声明的路径参数：会被校验、转换并写进 OpenAPI；
# request 则是整包原始请求，框架不解析它里面的任何东西。
@app.get("/items/{item_id}")
def read_root(item_id: str, request: Request):
    # 客户端 IP 这类信息只能从请求对象上拿；
    # request.client 可能为 None（比如某些测试/内部调用），要防一手。
    client_host = request.client.host if request.client else None
    return {"client_host": client_host, "item_id": item_id}


# 再多看几个 Request 上常用的原始信息：方法、完整 URL、请求头。
# 这些都不会出现在文档里，纯靠自己读、自己负责对错。
@app.get("/request-info")
def read_request_info(request: Request):
    return {
        "method": request.method,
        "url": str(request.url),
        "user_agent": request.headers.get("user-agent"),
        "query_params": dict(request.query_params),
    }


# 直接读请求体也是同理：await request.json() 拿到什么就是什么，
# 没有模型校验兜底，字段缺了、类型错了都要自己处理。
# 能用 Pydantic 模型声明的，优先正常声明，别绕开校验。
@app.post("/echo-raw")
async def echo_raw(request: Request):
    body = await request.json()
    return {"received": body}
