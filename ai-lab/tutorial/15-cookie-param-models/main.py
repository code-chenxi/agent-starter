# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/15-cookie-param-models/main.py
"""阶段 1-15 Cookie 参数模型：一组 Cookie 打包成一个 Pydantic 模型。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/15-cookie-param-models/main.py
注意：和单 Cookie 参数一样，/docs 里填了也发不出去，用 curl 带 Cookie 头验证。
"""

from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()


# 把相关的 Cookie 声明成模型字段：没默认值的必填，
# 有默认值的可选。模型可以在多个接口间复用。
class Cookies(BaseModel):
    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None


# 参数类型写模型、来源写 Cookie()，框架会逐个字段从 Cookie 里取值组装。
@app.get("/items/")
async def read_items(cookies: Annotated[Cookies, Cookie()]):
    return cookies


# 变体：禁止额外 Cookie。模型配置 extra="forbid" 后，
# 客户端多带一个没声明的 Cookie（比如 santa_tracker）就会收到 422。
class StrictCookies(BaseModel):
    model_config = {"extra": "forbid"}

    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None


@app.get("/items/strict/")
async def read_items_strict(cookies: Annotated[StrictCookies, Cookie()]):
    return cookies


# 组合用法：多个 Cookie 模型 + 单个 Cookie 参数可以出现在同一个接口里，
# 各自独立提取、独立校验。
class TrackingCookies(BaseModel):
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None


class SessionCookies(BaseModel):
    session_id: str


@app.get("/items/combined/")
async def read_items_combined(
    session: Annotated[SessionCookies, Cookie()],
    tracking: Annotated[TrackingCookies, Cookie()],
    ads_id: Annotated[str | None, Cookie()] = None,
):
    return {"session": session, "tracking": tracking, "ads_id": ads_id}


# 变体：extra="allow" 时，没声明的 Cookie 不会被拒，
# 而是作为额外字段收进模型里。
class LooseCookies(BaseModel):
    model_config = {"extra": "allow"}

    session_id: str


@app.get("/items/loose/")
async def read_items_loose(cookies: Annotated[LooseCookies, Cookie()]):
    return cookies


# 可选模型：类型写 模型 | None 且默认值 None。
# theme、locale 都不带时 preferences 是 None；
# 只要带了其中一个，就按模型校验、两个都要求有。
class Preferences(BaseModel):
    theme: str
    locale: str


@app.get("/items/preferences/")
async def read_items_preferences(
    preferences: Annotated[Preferences | None, Cookie()] = None,
):
    return preferences
