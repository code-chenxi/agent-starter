# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/14-header-params/main.py
"""阶段 1-14 请求头参数：用 Header() 标明参数从请求头里取。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/14-header-params/main.py
"""

from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()


# 参数名 user_agent 会自动对应到请求头 User-Agent：
# 下划线转连字符、大小写不敏感，所以 Python 里照常写蛇形命名即可。
# 不写 Header() 的话会被当成查询参数。
@app.get("/items/")
async def read_items(user_agent: Annotated[str | None, Header()] = None):
    return {"User-Agent": user_agent}


# 少数头的名字本身就带下划线，这时关掉自动转换，
# 参数 strange_header 就只匹配名为 strange_header 的头。
# 慎用：有些代理/服务器不支持带下划线的头名。
@app.get("/items/strange-header/")
async def read_items_strange_header(
    strange_header: Annotated[str | None, Header(convert_underscores=False)] = None,
):
    return {"strange_header": strange_header}


# 同一个头出现多次时，把类型写成 list[str] 就能把所有值都收进来。
# 例如请求里带两行 X-Token，响应里就是两个值的列表。
@app.get("/items/x-token/")
async def read_items_x_token(
    x_token: Annotated[list[str] | None, Header()] = None,
):
    return {"X-Token values": x_token}
