# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/05-custom-response/main.py
"""阶段 2 / 05-custom-response：自定义响应类。

默认回 JSON；想回 HTML、纯文本、重定向、文件、流，
要么在装饰器里用 response_class 声明用哪个响应类包装返回值，
要么在函数里直接 return 一个 Response 对象（文档就记录不到了）。
自造响应类之前，先看看现成的这些够不够用。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/05-custom-response/main.py`
"""

import asyncio
import json
import os
import tempfile
from typing import Any

from fastapi import FastAPI, Response
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    RedirectResponse,
    StreamingResponse,
)
from pydantic import BaseModel

app = FastAPI()


# 先看 JSON 的正道：声明返回类型（响应模型）、不写 response_class，
# 序列化由 Pydantic 在 Rust 侧完成，这是性能最好的写法。
class Item(BaseModel):
    name: str
    price: float


@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item


# 如果在 response_class 里声明 JSONResponse，返回数据仍会过响应模型过滤，
# 但之后是先经 jsonable_encoder 转换、再由标准库 json 序列化，
# 比上面的响应模型直出慢一截，一般没必要这么写，这里只作对照演示。
@app.get("/items/json-response-class/", response_class=JSONResponse)
async def read_item_json_response_class():
    return {"message": "Hello World"}


# HTML 响应写法一：response_class=HTMLResponse，函数只管 return HTML 字符串，
# 框架负责包装，Content-Type 是 text/html，OpenAPI 里也如实记录。
@app.get("/items/", response_class=HTMLResponse)
async def read_items_html():
    return """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """


# HTML 响应写法二：直接 return 一个 HTMLResponse 对象。
# 实际发出的头和状态码都以这个对象为准，
# 但 OpenAPI 文档记录不到它的媒体类型，交互文档里也看不出来。
@app.get("/items/direct/")
async def read_items_html_direct():
    html_content = """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)


# 两者结合：函数里照样直接返回 Response（比如由别的函数生成的），
# 同时在装饰器里声明 response_class，纯粹为了让 OpenAPI 把媒体类型记上。
def generate_html_response():
    html_content = """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)


@app.get("/items/documented-override/", response_class=HTMLResponse)
async def read_items_html_documented_override():
    return generate_html_response()


# Response 是所有响应类的父类，也可以直接用它回任意内容：
# content 放字符串或 bytes，media_type 说明类型，
# Content-Length 和 Content-Type 头框架会自动补上。
@app.get("/legacy/")
def get_legacy_data():
    data = """<?xml version="1.0"?>
    <shampoo>
    <Header>
        Apply shampoo here.
    </Header>
    <Body>
        You'll have to use soap here.
    </Body>
    </shampoo>
    """
    return Response(content=data, media_type="application/xml")


# PlainTextResponse 回纯文本，Content-Type 是 text/plain。
@app.get("/plain-text/", response_class=PlainTextResponse)
async def main_plain_text():
    return "Hello World"


# RedirectResponse 做重定向，默认状态码 307（临时重定向、方法不变）。
# 写法一：直接 return 一个 RedirectResponse，地址传给它。
@app.get("/typer")
async def redirect_typer():
    return RedirectResponse("https://typer.tiangolo.com")


# 写法二：response_class=RedirectResponse，函数只 return 目标 URL 字符串，
# 状态码用 RedirectResponse 的默认值 307。
@app.get("/fastapi", response_class=RedirectResponse)
async def redirect_fastapi():
    return "https://fastapi.tiangolo.com"


# 想换重定向状态码，就把 status_code 和 response_class 一起写在装饰器里。
@app.get("/pydantic", response_class=RedirectResponse, status_code=302)
async def redirect_pydantic():
    return "https://docs.pydantic.dev/"


# StreamingResponse 接收一个生成器，逐块流式发送响应体。
# 这里假装在流式发视频字节；每轮 await 一下是给事件循环留取消的机会，
# 不然生成器没有 await 点，客户端断开时也停不下来。
# 文档原例用 anyio.sleep，它没声明在本项目依赖里，
# 这里改用标准库 asyncio.sleep，效果一样、不新增依赖。
# 另外日常写流式更推荐 01-stream-data 那种 response_class 加 yield 的写法，
# 取消处理框架替你兜底。
async def fake_video_streamer():
    for i in range(10):
        yield b"some fake video bytes"
        await asyncio.sleep(0)


@app.get("/stream-video")
async def main_stream_video():
    return StreamingResponse(fake_video_streamer())


# FileResponse 异步把文件作为响应发出去，会自动带上
# Content-Length、Last-Modified、ETag 等头；media_type 不写就按文件名推断。
# 文档里假定有个 large-video-file.mp4，这里没有这个文件，
# 就在临时目录生成一个占位文件，让接口真的能跑通。
_video_fd, some_file_path = tempfile.mkstemp(suffix=".mp4", prefix="large-video-file-")
with os.fdopen(_video_fd, "wb") as _video_file:
    _video_file.write(b"fake mp4 bytes for the FileResponse demo")


# 写法一：直接 return FileResponse，路径传给它。
@app.get("/file")
async def main_file():
    return FileResponse(some_file_path)


# 写法二：response_class=FileResponse，函数只 return 文件路径字符串。
@app.get("/file/by-class", response_class=FileResponse)
async def main_file_by_class():
    return some_file_path


# 自造响应类：继承 Response、声明 media_type、实现 render(content) 返回 bytes。
# 文档原例用 orjson 做带缩进的 JSON 输出，但 orjson 没声明在本项目依赖里，
# 这里用标准库 json 实现同样的缩进效果，不新增依赖；
# 真要 orjson 的性能时再正式引入，并把 render 换成 orjson.dumps。
# 顺带一提，纯拼性能的话响应模型直出通常已经够快，未必需要 orjson。
class CustomIndentedJSONResponse(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")


@app.get("/custom-json/", response_class=CustomIndentedJSONResponse)
async def main_custom_json():
    return {"message": "Hello World"}


# 默认响应类：建应用（或 APIRouter）时传 default_response_class，
# 该应用所有接口默认都用它包装返回值，单条接口仍可用 response_class 覆盖。
# 它和主 app 的默认 JSON 冲突，没法塞进同一个 app，
# 所以单独建一个 html_app 并挂到 /html-app 下面演示，
# 访问 /html-app/items/ 看到的就是默认 HTML 响应。
html_app = FastAPI(default_response_class=HTMLResponse)


@html_app.get("/items/")
async def read_items_default_html():
    return "<h1>Items</h1><p>This is a list of items.</p>"


app.mount("/html-app", html_app)
