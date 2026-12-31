# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/36-security-get-current-user/main.py
"""阶段 1-36：获取当前用户。

上一节接口拿到的是令牌字符串，业务真正想要的是“当前用户”。
做法是再叠一层依赖：oauth2_scheme 抽令牌 -> get_current_user
把令牌换成用户对象 -> 接口直接用用户。安全代码只写一次，
多少个接口都能复用同一条依赖链。
"""

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


# 用户模型：字段按自己业务定，不必照抄这个形状。
class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None


def fake_decode_token(token):
    # 假解码：不查库、不验签，直接拼一个用户出来，
    # 只为演示“令牌 -> 用户”这一步的位置，毫无安全性。
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    # 子依赖先把令牌字符串送进来，这里再把它换成用户对象。
    user = fake_decode_token(token)
    return user


@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    # 注解写 User，编辑器就知道 current_user 有哪些属性；
    # 因为走了 Depends，框架不会把它误认成请求体。
    return current_user


# 对照组：上一节的写法，接口直接拿令牌字符串。
@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}


# 注入什么类型完全自选：只要用户名时，依赖返回字符串也行，
# dict、数据库模型实例同理，框架不挑。
async def get_current_username(
    current_user: Annotated[User, Depends(get_current_user)],
):
    return current_user.username


@app.get("/users/me/username")
async def read_my_username(
    username: Annotated[str, Depends(get_current_username)],
):
    return {"username": username}
