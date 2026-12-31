# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/16-header-param-models/main.py
"""阶段 1-16 请求头参数模型：一组请求头打包成一个 Pydantic 模型。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/16-header-param-models/main.py
"""

from typing import Annotated

from fastapi import FastAPI, Header
from pydantic import BaseModel, Field

app = FastAPI()


# 字段名照常蛇形：save_data 对应 save-data、x_tag 对应 x-tag，
# 下划线转连字符的规则和单个 Header 参数一致。
# x_tag 是 list，重复出现的 X-Tag 头会全部收进来。
class CommonHeaders(BaseModel):
    host: str
    save_data: bool
    if_modified_since: str | None = None
    traceparent: str | None = None
    x_tag: list[str] = []


# 参数类型写模型、来源写 Header()，框架逐字段从请求头里取值组装。
@app.get("/items/")
async def read_items(headers: Annotated[CommonHeaders, Header()]):
    return headers


# 变体：extra="forbid" 禁止额外请求头。
# 注意真实请求总会带一堆标准头（accept、connection 等），
# 所以这个接口实际调用大概率 422——它演示的是配置写法，日常慎用。
class StrictHeaders(BaseModel):
    model_config = {"extra": "forbid"}

    host: str
    save_data: bool
    if_modified_since: str | None = None
    traceparent: str | None = None
    x_tag: list[str] = []


@app.get("/items/strict/")
async def read_items_strict(headers: Annotated[StrictHeaders, Header()]):
    return headers


# 变体：关掉下划线转换后，字段 save_data 就只匹配名为 save_data 的头。
# 慎用：有些代理/服务器不支持带下划线的头名。
@app.get("/items/no-convert/")
async def read_items_no_convert(
    headers: Annotated[CommonHeaders, Header(convert_underscores=False)],
):
    return headers


# 组合用法：多个头模型 + 单个头参数可以共存，各自独立提取校验。
# 字段写了别名（alias）时，别名原样作为头名，不再做下划线转换。
class ClientHeaders(BaseModel):
    x_client_name: str
    x_client_version: str


class AliasedHeaders(BaseModel):
    # 头名就叫 X-Custom-Trace，字段名保持 Python 风格。
    trace_id: str | None = Field(default=None, alias="X-Custom-Trace")


@app.get("/items/combined/")
async def read_items_combined(
    client: Annotated[ClientHeaders, Header()],
    aliased: Annotated[AliasedHeaders, Header()],
    user_agent: Annotated[str | None, Header()] = None,
):
    return {"client": client, "aliased": aliased, "user_agent": user_agent}


# 可选模型：类型写 模型 | None 且默认值 None。
# 两个头都不带时 client 是 None；带了任意一个就要求两个都齐。
# 注意 Host 这类必带头在 extra="allow" 时会让模型被视为"已提供"，
# 这里用默认 extra 行为，所以不带客户端头时返回 null。
@app.get("/items/optional/")
async def read_items_optional(
    client: Annotated[ClientHeaders | None, Header()] = None,
):
    return client
