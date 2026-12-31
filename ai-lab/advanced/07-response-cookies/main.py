# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/07-response-cookies/main.py
"""阶段 2 / 07-response-cookies：给响应设置 Cookie。

两种写法：声明一个 Response 参数往临时响应里种 Cookie 后照常返回对象；
或者自己拼一个 JSONResponse、种好 Cookie 再直接返回。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/07-response-cookies/main.py`
"""

from fastapi import Depends, FastAPI, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()


# 写法一：在参数里声明 response: Response，拿到一个临时响应对象，
# 在它身上 set_cookie；函数照常 return dict 即可。
# 框架最后会把临时响应里的 Cookie（以及头、状态码）合并进真正的响应。
@app.post("/cookie-and-object/")
def create_cookie_with_object(response: Response):
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return {"message": "Come to the dark side, we have cookies"}


# 临时响应合并的细节：就算声明了 response_model，它照样会过滤返回值，
# 多出来的 internal 字段不会发给客户端，Cookie 也照样带上。
class Message(BaseModel):
    message: str


@app.post("/cookie-and-model/", response_model=Message)
def create_cookie_with_model(response: Response):
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return {"message": "Come to the dark side, we have cookies", "internal": "secret"}


# Response 参数不只能写在路径操作函数里，依赖项里声明也行：
# 依赖先执行、把 Cookie 种进同一份临时响应，接口本身不用管这件事。
def set_session_cookie(response: Response):
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")


@app.post("/cookie-via-dependency/", dependencies=[Depends(set_session_cookie)])
def create_cookie_via_dependency():
    return {"message": "Come to the dark side, we have cookies"}


# 写法二：直接返回 Response。自己建 JSONResponse、种 Cookie、返回它。
# 这种写法框架原样发出、不做模型过滤，所以 content 的数据对不对、
# 有没有把不该发出去的字段带上，都得自己负责。
@app.post("/cookie/")
def create_cookie_directly():
    content = {"message": "Come to the dark side, we have cookies"}
    response = JSONResponse(content=content)
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return response
