# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/07-query-param-models/main.py
"""阶段 1 / 07-query-param-models：查询参数模型。

把一组相关的查询参数收进一个 Pydantic 模型，用 Annotated[模型, Query()]
声明，框架会把查询串逐字段填进模型并校验。文档的四个变体
（基础版、禁止额外参数、组合多个模型、可选模型）用不同路由共存。
"""

from datetime import date
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()


# --- 基础版：分页+排序+标签收成一个 FilterParams 模型 ---
class FilterParams(BaseModel):
    # Field(默认值, 约束...)：limit 默认 100 且必须在 1~100 之间。
    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)  # 偏移量不能为负
    # Literal 把取值限定为两个字符串之一，传别的直接 422。
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []  # 多值参数：?tags=a&tags=b 收集成列表


@app.get("/items/")
async def read_items(filter_query: Annotated[FilterParams, Query()]):
    # Query() 告诉框架：这个模型的参数来自查询串而非请求体；
    # 每个字段在文档里都会单独列出。直接 return 模型即可序列化。
    return filter_query


# --- 禁止额外参数：传了模型里没有的查询参数就报错 ---
class FilterParamsStrict(BaseModel):
    # extra="forbid" 是 Pydantic 的模型配置：多传未知字段直接 422，
    # 默认行为则是忽略多余参数。文档里类名仍叫 FilterParams，
    # 这里改名以便与基础版共存，字段定义完全一致。
    model_config = {"extra": "forbid"}

    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []


@app.get("/items-strict/")
async def read_items_strict(filter_query: Annotated[FilterParamsStrict, Query()]):
    return filter_query


# --- 组合参数模型：一个接口可以同时用多个查询模型 + 普通参数 ---
class Pagination(BaseModel):
    limit: int = Field(10, ge=1)
    offset: int = Field(0, ge=0)


class Filters(BaseModel):
    tags: list[str] = []


@app.get("/items-combined/")
def read_items_combined(
    pagination: Annotated[Pagination, Query()],
    filters: Annotated[Filters, Query()],
    search: str | None = None,
):
    # 两个模型的字段平铺在同一条查询串里（如 ?limit=5&tags=a&search=x），
    # 框架按字段名分别填入；普通参数 search 照常工作。
    # 文档这版用的是普通 def，这里保留，顺带对照 async 版。
    return {"pagination": pagination, "filters": filters, "search": search}


# --- 可选查询参数模型：整组参数可以一起不传 ---
class DateRange(BaseModel):
    start: date  # date 类型会自动把 "2026-12-25" 转成日期对象
    end: date


@app.get("/items-date-range/")
async def read_items_date_range(
    limit: int = 10,
    date_range: Annotated[DateRange | None, Query()] = None,
):
    # 模型类型写成 DateRange | None 且默认 None，表示整组可选：
    # 要么 start/end 都不传（date_range 为 None），要么都传齐。
    return {"limit": limit, "date_range": date_range}
