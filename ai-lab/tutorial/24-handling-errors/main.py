# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/24-handling-errors/main.py
"""阶段 1-24 错误处理：业务错误抛 HTTPException，自定义异常挂处理器。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/24-handling-errors/main.py
说明：异常处理器是按 app 注册的，同一类异常在一个 app 里只能有一个处理器。
文档里几种互相冲突的处理器写法没法共存于同一个 app，
所以下面拆成 app / app_plain_text / app_validation_body / app_reuse_default
四个应用各自演示；真正启动时跑的是 app，其余三个导入后可单独挂载或测试。
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

items = {"foo": "The Foo Wrestlers"}


# 最基本的用法：业务上找不到就 raise HTTPException，
# 框架把它转成 {"detail": "Item not found"} 的 JSON 响应，状态码 404。
# 注意是 raise（抛异常中断函数），不是 return。
@app.get("/items/{item_id}")
async def read_item(item_id: str):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"item": items[item_id]}


# 抛错时还能带自定义响应头，方便客户端按头做特殊处理。
@app.get("/items-header/{item_id}")
async def read_item_header(item_id: str):
    if item_id not in items:
        raise HTTPException(
            status_code=404,
            detail="Item not found",
            headers={"X-Error": "There goes my error"},
        )
    return {"item": items[item_id]}


# 自定义异常：先定义异常类，再用 @app.exception_handler 注册处理器，
# 决定它转成什么响应（这里是 418 + 一段 JSON）。
class UnicornException(Exception):
    def __init__(self, name: str):
        self.name = name


@app.exception_handler(UnicornException)
async def unicorn_exception_handler(request: Request, exc: UnicornException):
    return JSONResponse(
        status_code=418,
        content={"message": f"Oops! {exc.name} did something. There goes a rainbow..."},
    )


@app.get("/unicorns/{name}")
async def read_unicorn(name: str):
    if name == "yolo":
        raise UnicornException(name=name)
    return {"unicorn_name": name}


# ---- 变体一：覆盖默认处理器，错误改成纯文本返回 ----
# 注册时要用 Starlette 的 HTTPException（FastAPI 的是它的子类），
# 这样框架内部抛的 HTTP 异常也能被这个处理器接住。
# 校验错误 RequestValidationError 也一并改成纯文本、状态码 400。
app_plain_text = FastAPI()


@app_plain_text.exception_handler(StarletteHTTPException)
async def plain_http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)


@app_plain_text.exception_handler(RequestValidationError)
async def plain_validation_exception_handler(request, exc: RequestValidationError):
    # 只挑每个错误的字段位置和信息拼起来，不把异常对象原样转字符串返回，
    # 免得把文件名行号之类的内部细节泄露出去。
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)


@app_plain_text.get("/items/{item_id}")
async def read_item_plain(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}


# ---- 变体二：校验错误响应里带上原始请求体，方便调试 ----
# RequestValidationError.body 就是客户端发来的无效数据；
# jsonable_encoder 负责把 errors() 里可能不可 JSON 化的内容转好。
app_validation_body = FastAPI()


@app_validation_body.exception_handler(RequestValidationError)
async def body_validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    return JSONResponse(
        status_code=422,
        content=jsonable_encoder({"detail": exc.errors(), "body": exc.body}),
    )


class Item(BaseModel):
    title: str
    size: int


@app_validation_body.post("/items/")
async def create_item(item: Item):
    return item


# ---- 变体三：处理器里先做自己的事，再复用框架默认处理器 ----
# 适合"想打日志/打点，但响应格式保持默认"的场景。
app_reuse_default = FastAPI()


@app_reuse_default.exception_handler(StarletteHTTPException)
async def logging_http_exception_handler(request, exc):
    print(f"OMG! An HTTP error!: {repr(exc)}")
    return await http_exception_handler(request, exc)


@app_reuse_default.exception_handler(RequestValidationError)
async def logging_validation_exception_handler(request, exc):
    print(f"OMG! The client sent invalid data!: {exc}")
    return await request_validation_exception_handler(request, exc)


@app_reuse_default.get("/items/{item_id}")
async def read_item_reuse(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
