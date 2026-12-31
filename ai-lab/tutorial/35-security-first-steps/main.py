# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/35-security-first-steps/main.py
"""阶段 1-35：安全第一步，OAuth2 密码模式骨架。

流程形状先搭起来：前端把用户名密码以表单形式发到 tokenUrl，
换回一个令牌；之后每次请求带 "Authorization: Bearer <令牌>"。
本节只声明方案、让接口能拿到令牌字符串，
发令牌的 /token 接口还没实现，文档里的授权表单暂时不会生效，
令牌真假也还没人校验——这些在后面两节补上。
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

# tokenUrl 只是声明“去哪拿令牌”，不会自动创建那个接口；
# 它会写进 OpenAPI，交互式文档的 Authorize 表单就靠它工作。
# 用相对地址，应用挂在子路径或代理后面时也能指对地方。
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    # 能进到函数里，说明请求带了 Bearer 头，token 就是头里的字符串。
    # 缺头或格式不对时框架直接回 401，根本不会执行到这里。
    # 注意此时还没验证令牌是否有效，别把“拿到字符串”当成“已认证”。
    return {"token": token}
