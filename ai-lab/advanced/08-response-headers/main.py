# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/08-response-headers/main.py
"""阶段 2 / 08-response-headers：给响应设置自定义头。

和 Cookie 那节同理：要么往 Response 参数这个临时响应里写头后照常返回对象，
要么自己拼 JSONResponse 并把 headers 一并传进去直接返回。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/08-response-headers/main.py`
"""

from fastapi import Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

# 自定义头（比如 X-Cat-Dog）默认浏览器里的 JS 是读不到的；
# 想让跨源前端能读到，要在 CORS 配置的 expose_headers 里点名放行。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    expose_headers=["X-Cat-Dog"],
)


# 写法一：声明 response: Response 参数，往临时响应里写头，
# 然后照常 return dict；框架会把临时响应里的头合并进最终响应。
@app.get("/headers-and-object/")
def get_headers_with_object(response: Response):
    response.headers["X-Cat-Dog"] = "alone in the world"
    return {"message": "Hello World"}


# 就算声明了 response_model，它仍会过滤返回值（internal 不会外发），
# 临时响应里写的头也照样合并进去，两件事互不影响。
class Message(BaseModel):
    message: str


@app.get("/headers-and-model/", response_model=Message)
def get_headers_with_model(response: Response):
    response.headers["X-Cat-Dog"] = "alone in the world"
    return {"message": "Hello World", "internal": "secret"}


# Response 参数也可以声明在依赖项里，由依赖统一给响应加头，
# 接口函数本身就不用关心这个头了。
def set_cat_dog_header(response: Response):
    response.headers["X-Cat-Dog"] = "alone in the world"


@app.get("/headers-via-dependency/", dependencies=[Depends(set_cat_dog_header)])
def get_headers_via_dependency():
    return {"message": "Hello World"}


# 写法二：直接返回 Response，把 headers 作为参数传给 JSONResponse。
# 这种写法框架原样发出、不做模型过滤，数据正确性自己负责。
@app.get("/headers/")
def get_headers_directly():
    content = {"message": "Hello World"}
    headers = {"X-Cat-Dog": "alone in the world", "Content-Language": "en-US"}
    return JSONResponse(content=content, headers=headers)
