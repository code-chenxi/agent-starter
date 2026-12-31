# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/20-request-forms/main.py
"""阶段 1-20 表单请求：字段用 Form() 声明，从表单编码里取，不走 JSON。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/20-request-forms/main.py
依赖提醒：解析表单需要 python-multipart，fastapi[standard] 已包含。
"""

from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()


# 表单数据的编码是 application/x-www-form-urlencoded（带文件时是
# multipart/form-data），和 JSON 不是一回事，所以要用 Form() 标明来源，
# 框架才知道去表单字段里找，而不是去 JSON 请求体里找。
# 一个接口里声明了 Form 字段，就不能再混 JSON 的 Body 字段。
@app.post("/login/")
async def login(username: Annotated[str, Form()], password: Annotated[str, Form()]):
    # 演示而已：只回用户名，密码不回显。
    return {"username": username}


# 布尔表单字段：HTML 复选框没勾选时浏览器干脆不发这个字段，
# 所以给默认值 False，没收到就当作没勾选。
# 勾选时浏览器发 "on"，框架会把它解析成 True。
@app.post("/preferences/")
async def update_preferences(subscribe: Annotated[bool, Form()] = False):
    return {"subscribe": subscribe}
