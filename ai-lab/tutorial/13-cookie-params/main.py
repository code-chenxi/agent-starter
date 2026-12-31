# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/13-cookie-params/main.py
"""阶段 1-13 Cookie 参数：用 Cookie() 标明参数从 Cookie 里取。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/13-cookie-params/main.py
注意：在 /docs 页面里填 Cookie 点 Execute 往往发不出去（浏览器对 Cookie
处理特殊），想验证可以用 curl 带 -H "Cookie: ads_id=xxx" 请求。
"""

from typing import Annotated

from fastapi import Cookie, FastAPI

app = FastAPI()


# 关键就是 Annotated[..., Cookie()]：不写 Cookie() 的话，
# 这个参数会被当成查询参数（?ads_id=...）去找。
# 类型写 str | None 并给默认值 None，表示没带这个 Cookie 也不报错。
@app.get("/items/")
async def read_items(ads_id: Annotated[str | None, Cookie()] = None):
    # 提醒自己：Cookie 是客户端发来的，值不可信，
    # 真正的身份/权限判断要拿它去服务端查证，不能直接当真。
    return {"ads_id": ads_id}


# Cookie() 里还能像 Query() 一样加校验和说明，这里演示长度限制。
@app.get("/items/validated/")
async def read_items_validated(
    ads_id: Annotated[
        str | None,
        Cookie(min_length=3, description="广告追踪 ID，至少 3 个字符"),
    ] = None,
):
    return {"ads_id": ads_id}
