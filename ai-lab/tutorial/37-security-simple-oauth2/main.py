# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/37-security-simple-oauth2/main.py
"""阶段 1-37：简单 OAuth2，把登录校验补真。

这一节把缺的 /token 接口补上：收表单里的 username/password，
查用户、比对密码哈希，通过了就发令牌。
但要清楚它的成色：令牌就是用户名本身、哈希是假的，
谁都能伪造——它只演示流程形状，真正的安全版本在下一节。
"""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
    OAuth2PasswordRequestFormStrict,
)
from pydantic import BaseModel

# 假用户库：存的是“哈希后”的密码，永远不要存明文。
# alice 是被禁用用户，用来演示后面那层 active 检查。
fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()


def fake_hash_password(password: str):
    # 假哈希：只是加个前缀，真实项目要用专门的密码哈希算法，
    # 目的是库被盗时攻击者也拿不到明文密码。
    return "fakehashed" + password


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


# 对外展示的用户模型，不含密码字段。
class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None


# 库里存的用户多一个哈希密码字段，继承 User 再加一列。
class UserInDB(User):
    hashed_password: str


def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        # ** 把 dict 的键值展开成关键字参数，等价于逐个字段传参。
        return UserInDB(**user_dict)


def fake_decode_token(token):
    # 令牌即用户名，直接拿它查库——不提供任何安全性，
    # 知道别人用户名就能冒充，这正是下一节要解决的。
    user = get_user(fake_users_db, token)
    return user


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        # 查不到用户回 401，并按规范带上 WWW-Authenticate 头。
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    # 禁用检查单独一层：认证通过不等于账号可用。
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    # OAuth2 要求登录用表单数据（不是 JSON），字段名固定
    # username/password；表单类还带 scope、grant_type 等可选字段，
    # 其中 scopes 属性是已拆好的权限字符串列表，本例不用。
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        # 用户不存在和密码错误回同一句提示，不给攻击者区分的机会。
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    # 响应必须是含 access_token 和 token_type 的 JSON 对象；
    # 这里令牌直接用用户名，极不安全，仅演示形状。
    return {"access_token": user.username, "token_type": "bearer"}


@app.post("/token-strict")
async def login_strict(
    form_data: Annotated[OAuth2PasswordRequestFormStrict, Depends()],
):
    # Strict 版额外强制 grant_type 必须等于 "password"，
    # 其余校验与上面完全一致，这里复用同一套逻辑演示入口差异。
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    if fake_hash_password(form_data.password) != user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    return {"access_token": user.username, "token_type": "bearer"}


@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    # 能进到这里，说明令牌有效、用户存在且未被禁用。
    # 注意返回的实际对象是 UserInDB，没设 response_model 时
    # hashed_password 也会出现在响应里——真实项目应像下面那样收口。
    return current_user


@app.get("/users/me-safe", response_model=User)
async def read_users_me_safe(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    # response_model=User 把多余字段挡在响应之外，避免泄露哈希。
    return current_user
