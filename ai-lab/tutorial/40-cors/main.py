# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/40-cors/main.py
"""阶段 1 第 40 节：CORS 跨域。

浏览器同源策略会拦跨源的 JS 请求；服务端用 CORS 中间件
声明“哪些源可以来”，浏览器看到放行头才把响应交给前端代码。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# 允许的源白名单：协议 + 域名 + 端口三者都算，差一个就是不同源。
origins = [
    "http://localhost.tiangolo.com",
    "https://localhost.tiangolo.com",
    "http://localhost",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,  # 只放行名单里的源
    allow_credentials=True,  # 允许带 Cookie / Authorization 头
    allow_methods=["*"],  # 允许所有标准方法（预检时声明）
    allow_headers=["*"],  # 允许前端带任意请求头
    expose_headers=["X-Process-Time"],  # 浏览器 JS 能读到的响应头
    max_age=600,  # 预检结果让浏览器缓存 600 秒，少发 OPTIONS
)


class Item(BaseModel):
    name: str


@app.get("/")
async def main():
    """最简单的跨域可访问接口。"""
    return {"message": "Hello World"}


@app.post("/items/")
async def create_item(item: Item):
    """POST 会触发预检：浏览器先发 OPTIONS 问路，中间件自动应答。"""
    return item


# ---- 备选写法一：通配符源（不带凭证时才适合） ----
# allow_origins=["*"] 表示谁都能跨域读，但带 Cookie/令牌的请求
# 浏览器不认通配符，所以公开只读 API 才这么配。
app_wildcard = FastAPI()
app_wildcard.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=[],
)


@app_wildcard.get("/")
async def wildcard_main():
    return {"message": "public, anyone can read"}


# ---- 备选写法二：正则匹配源 + 显式方法/头 ----
# 子域名很多时用正则；带凭证时方法与头也应写明确清单。
app_regex = FastAPI()
app_regex.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https://.*\.example\.org",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Process-Time"],
    max_age=600,
)


@app_regex.get("/")
async def regex_main():
    return {"message": "only *.example.org over https"}
