"""清单 阶段1 24-handling-errors：错误处理（HTTPException / 自定义异常 / 校验错误）。
运行：.venv-learning/bin/python examples/stage1/24_handling_errors.py
"""
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI(title="errors demo")

TOOLS = {"calculator": "算术", "make_todo": "待办"}


# 1) HTTPException：业务错误的标准抛法，detail 可以是字符串也可以是结构化数据
@app.get("/tools/{name}")
def get_tool(name: str):
    if name not in TOOLS:
        raise HTTPException(status_code=404, detail=f"未知工具: {name}")
    return {"name": name, "desc": TOOLS[name]}


# detail 用 dict 时响应体是 {"detail": {...}}，适合带错误码给前端分发
@app.post("/agent")
def agent(tool: str):
    if tool not in TOOLS:
        raise HTTPException(status_code=422, detail={
            "code": "unknown_tool", "tool": tool,
            "available": sorted(TOOLS)})
    return {"tool": tool, "result": "ok"}


# 2) 自定义异常 + 异常处理器：领域错误与 HTTP 层解耦
class QuotaExceeded(Exception):
    def __init__(self, limit: int):
        self.limit = limit


@app.exception_handler(QuotaExceeded)
async def quota_handler(request: Request, exc: QuotaExceeded):
    return JSONResponse(status_code=429, content={
        "detail": f"今日配额已用完（上限 {exc.limit} 次）",
        "code": "quota_exceeded"})


@app.get("/quota-demo")
def quota_demo():
    raise QuotaExceeded(limit=100)


# 3) 覆盖校验错误格式：默认 422 的 detail 是列表，可改成统一信封
@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={
        "detail": "参数校验失败", "code": "validation_error",
        "errors": [{"field": ".".join(str(p) for p in e["loc"]),
                    "msg": e["msg"]} for e in exc.errors()]})


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)


@app.post("/echo")
def echo(req: AgentRequest):
    return {"text": req.text}


# 4) HTTPException 可带 headers，如 401 必须带 WWW-Authenticate
@app.get("/private")
def private():
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="未登录",
        headers={"WWW-Authenticate": "Bearer"})


if __name__ == "__main__":
    # raise_server_exceptions=False 才能看到 500 类响应，这里用不到但先知道
    client = TestClient(app)
    r = client.get("/tools/nope")
    print("GET /tools/nope ->", r.status_code, r.json())
    assert r.status_code == 404 and "未知工具" in r.json()["detail"]

    r = client.post("/agent?tool=nope")
    print("POST /agent?tool=nope ->", r.status_code, r.json())
    assert r.json()["detail"]["code"] == "unknown_tool"

    r = client.get("/quota-demo")
    print("GET /quota-demo ->", r.status_code, r.json())
    assert r.status_code == 429 and r.json()["code"] == "quota_exceeded"

    r = client.post("/echo", json={"text": ""})
    print("POST /echo 空 text ->", r.status_code, r.json())
    assert r.status_code == 422 and r.json()["code"] == "validation_error"

    r = client.get("/private")
    print("GET /private ->", r.status_code, r.headers.get("www-authenticate"))
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"
    print("OK 24-handling-errors")
