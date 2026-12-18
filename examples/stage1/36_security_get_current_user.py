# 36-security-get-current-user：token -> 当前用户（假用户库）
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

fake_users_db = {
    "chenxi": {"username": "chenxi", "email": "c@example.com",
               "hashed_password": "fakehashedsecret", "disabled": False},
    "banned": {"username": "banned", "email": "b@example.com",
               "hashed_password": "fakehashedsecret2", "disabled": True},
}


class User(BaseModel):
    username: str
    email: str | None = None
    disabled: bool | None = None


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    record = fake_users_db.get(token)  # 本节 token 就是用户名
    if not record:
        raise HTTPException(401, "无效的认证凭据",
                            headers={"WWW-Authenticate": "Bearer"})
    return User(**record)  # 转成不含哈希的模型


async def get_current_active_user(
        current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.disabled:
        raise HTTPException(400, "用户已被禁用")
    return current_user


@app.get("/users/me", response_model=User)
async def read_me(current_user: Annotated[User, Depends(get_current_active_user)]):
    return current_user


if __name__ == "__main__":
    client = TestClient(app)
    r = client.get("/users/me", headers={"Authorization": "Bearer chenxi"})
    assert r.status_code == 200 and "hashed_password" not in r.json()
    assert client.get("/users/me",
                      headers={"Authorization": "Bearer banned"}).status_code == 400
    assert client.get("/users/me",
                      headers={"Authorization": "Bearer nobody"}).status_code == 401
    print("36 OK：正常用户 200（无哈希）/ 禁用 400 / 不存在 401")
