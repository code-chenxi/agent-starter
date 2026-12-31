# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/11-security/main.py
"""阶段 2 / 11-security：安全进阶（总览页）。

这一节本身没有代码，只是说明：教程里学过的安全基础之上，
后面几节再补额外的方案，且都建立在同一套概念上。
这里写一个最小演示，把后续章节的入口列出来当路标。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/11-security/main.py`
"""

from fastapi import FastAPI

app = FastAPI()


# 总览页没有要实现的安全方案，真正的代码在后面两节：
# - 12-security-oauth2-scopes：OAuth2 作用域，做细粒度权限；
# - 13-security-http-basic-auth：HTTP Basic，最简单的用户名密码。
# 前提是先读过阶段 1 的安全教程（OAuth2 密码流、JWT 等），
# 后面几节默认那些概念已经会了，只讲新增的部分。
@app.get("/")
async def root():
    return {
        "message": "安全进阶总览：按用例去对应章节找方案",
        "next": [
            "12-security-oauth2-scopes",
            "13-security-http-basic-auth",
        ],
    }
