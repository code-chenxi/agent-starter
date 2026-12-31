# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/34-strict-content-type/main.py
"""阶段 2 / 34-strict-content-type：只认带 JSON 标记的请求体。

默认行为：只有 Content-Type 表明是 JSON（如 application/json）时，
FastAPI 才把请求体按 JSON 解析；没这个头、或写的是 text/plain，就不认。
这道检查主要防本地/内网应用的 CSRF：浏览器跨源发纯文本请求不用预检，
恶意网站就能偷偷打你本机没做认证的接口（哪怕它读不到响应，也能改状态）。
应用若在公网且接口本身有认证，这层风险就小得多。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/34-strict-content-type/main.py`
"""

from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    price: float


# 反面写法（不要这样写）：把请求体包成 Pydantic 的 Json[Item]。
# Json 类型会在验证时自己从字符串/字节里解 JSON，于是哪怕开了严格检查，
# 用 text/plain 发来的 JSON 也能被接受，等于把这道防线绕过去了。
# 正确做法就是下面这样，直接声明期望的类型 Item。
#
#     from pydantic import Json
#     async def create_item(item: Json[Item]): ...   # 不要用


def build_strict_app() -> FastAPI:
    """默认版：strict_content_type 不传即为严格模式（0.132.0 起的行为）。

    不带 Content-Type、或带 text/plain 的 JSON 请求体都会被拒绝（422）。
    """
    strict_app = FastAPI()

    @strict_app.post("/items/")
    async def create_item(item: Item):
        return item

    return strict_app


# 主应用按文档示例关掉严格检查：兼容那些不发 Content-Type 头的老客户端，
# 缺头时也把请求体当 JSON 解析（这是旧版本 FastAPI 的行为）。
app = FastAPI(strict_content_type=False)


@app.post("/items/")
async def create_item(item: Item):
    return item


# 把严格版挂在 /strict 下对照：同一份 JSON，
# 发到 /items/（无 Content-Type）能过，发到 /strict/items/ 会被拒。
app.mount("/strict", build_strict_app())
