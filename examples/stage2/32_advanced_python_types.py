"""阶段2 32-advanced-python-types：Literal/判别联合/TypedDict 进接口。

运行：.venv-learning/bin/python examples/stage2/32_advanced_python_types.py
"""
from typing import Annotated, Literal, TypedDict, Union

from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class CalcCall(BaseModel):
    tool: Literal["calc"] = "calc"  # 判别字段：靠它选分支
    expr: str


class SearchCall(BaseModel):
    tool: Literal["search"] = "search"
    query: str


ToolCall = Annotated[Union[CalcCall, SearchCall], Field(discriminator="tool")]


class Usage(TypedDict):
    prompt_tokens: int
    completion_tokens: int


app = FastAPI()


@app.post("/dispatch")
def dispatch(call: ToolCall):
    return {"routed_to": call.tool, "type": type(call).__name__}


@app.get("/items")
def items(sort: Literal["asc", "desc"] = Query("asc")):
    return {"sort": sort}


if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/dispatch", json={"tool": "calc", "expr": "1+1"}).json())
    print(c.post("/dispatch", json={"tool": "search", "query": "fastapi"}).json())
    print("未知工具状态码:", c.post("/dispatch", json={"tool": "hack"}).status_code)
    print(c.get("/items", params={"sort": "desc"}).json())
    print("非法排序状态码:", c.get("/items", params={"sort": "random"}).status_code)
