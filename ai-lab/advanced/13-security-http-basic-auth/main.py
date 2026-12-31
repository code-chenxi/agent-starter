# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/13-security-http-basic-auth/main.py
"""阶段 2 / 13-security-http-basic-auth：HTTP 基本认证。

浏览器把用户名密码放进 Authorization 头随请求发来；
没带凭证或凭证不对就回 401，并用 WWW-Authenticate: Basic
让浏览器弹出它自带的登录框。校验时用 secrets.compare_digest
防时差攻击，非 ASCII 字符要先 UTF-8 编码成 bytes 再比。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/13-security-http-basic-auth/main.py`
"""

import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

# 安全方案对象：负责从请求头里解析 Basic 凭证。
# 还可以传 realm="..." 给登录框起个名字，会出现在 WWW-Authenticate 头里。
security = HTTPBasic()


# 简单版：只把解析到的凭证原样返回，看看它长什么样。
# 真实项目绝不能把密码回给客户端，这里纯粹是演示数据形状；
# 没带凭证访问时，框架会自动回 401 并带上 WWW-Authenticate: Basic。
@app.get("/users/me/simple")
def read_current_user_simple(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    return {"username": credentials.username, "password": credentials.password}


# 完整版：把校验抽成依赖，校验通过才把用户名交给路径操作函数。
def get_current_username(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    # compare_digest 对 str 只接受 ASCII；用户名可能带 á 这类字符，
    # 所以先把两边都 UTF-8 编码成 bytes 再比较。
    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = "stanleyjobson".encode("utf8")
    # 用 compare_digest 而不是 ==：== 发现第一个不同字符就提前返回，
    # 耗时随猜对的前缀长度变化，攻击者能靠计时逐字猜出凭证；
    # compare_digest 耗时与内容无关，把这条侧信道堵上。
    is_correct_username = secrets.compare_digest(
        current_username_bytes, correct_username_bytes
    )
    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = "swordfish".encode("utf8")
    is_correct_password = secrets.compare_digest(
        current_password_bytes, correct_password_bytes
    )
    # 用户名和密码都先比完再判断，避免短路泄露“哪一半对了”。
    if not (is_correct_username and is_correct_password):
        # 和没带凭证时一样回 401，并带 WWW-Authenticate，
        # 浏览器会再次弹出登录框。
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# 演示账号：stanleyjobson / swordfish。
@app.get("/users/me")
def read_current_user(username: Annotated[str, Depends(get_current_username)]):
    return {"username": username}
