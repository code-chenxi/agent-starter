# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/39-middleware/main.py
"""阶段 1 第 39 节：中间件。

中间件像洋葱皮：请求进来先穿过它，响应出去再穿回来。
call_next 是分界线——它之前是请求阶段，之后是响应阶段。
"""

import time

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI()


# 用装饰器注册的 HTTP 中间件：给每个响应加上处理耗时头。
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    # perf_counter 是单调时钟，测耗时比 time.time() 更靠谱。
    start_time = time.perf_counter()
    response = await call_next(request)  # 把请求交给后面的路由处理
    process_time = time.perf_counter() - start_time
    # X- 前缀表示自定义头；浏览器跨域想读它还得在 CORS 里 expose。
    response.headers["X-Process-Time"] = str(process_time)
    return response


# 下面两个类演示“多个中间件的栈式顺序”：
# 先 add 的在内层，后 add 的在外层。
# 请求方向：外层先跑；响应方向：外层后跑。
class MiddlewareA(BaseHTTPMiddleware):
    """内层中间件：请求阶段和响应阶段各留一个标记头。"""

    async def dispatch(self, request: Request, call_next):
        request.state.order = getattr(request.state, "order", []) + ["A-in"]
        response = await call_next(request)
        response.headers["X-Middleware-A"] = "inner"
        return response


class MiddlewareB(BaseHTTPMiddleware):
    """外层中间件：请求最先经过它，响应最后经过它。"""

    async def dispatch(self, request: Request, call_next):
        request.state.order = getattr(request.state, "order", []) + ["B-in"]
        response = await call_next(request)
        # 到这里时 A 已经处理完响应，所以能读到完整的进入顺序。
        response.headers["X-Middleware-B"] = "outer"
        response.headers["X-Middleware-Order"] = ">".join(request.state.order)
        return response


# 注册顺序决定层级：A 先注册在内层，B 后注册包在外面。
# 实际请求顺序是 B -> A -> 路由，响应顺序反过来。
# 注意上面的计时中间件注册得更早，所以它在最内层。
app.add_middleware(MiddlewareA)
app.add_middleware(MiddlewareB)


@app.get("/")
async def root(request: Request):
    """普通接口：响应头里能看到计时和中间件顺序标记。"""
    return {"message": "Hello World", "order": request.state.order}


@app.get("/items/{item_id}")
async def read_item(item_id: str):
    """再放一个接口，确认中间件对所有路径都生效。"""
    return {"item_id": item_id}


# 小提醒：带 yield 的依赖，其退出代码在中间件之后才跑；
# 后台任务则在所有中间件都跑完之后才执行（见第 45 节）。
