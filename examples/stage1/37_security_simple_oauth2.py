# 37-security-simple-oauth2：登录校验补真（假哈希+假 token，演示流程）
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def fake_hash_password(password: str) -> str:
    return "fakehashed" + password  # 仅演示形状，毫无安全性


fake_users_db = {
    "chenxi": {"username": "chenxi", "email": "c@example.com",
               "hashed_password": fake_hash_password("secret"), "disabled": False},
}


class User(BaseModel):
    username: str
    email: str | None = None
    disabled: bool | None = None


@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    record = fake_users_db.get(form.username)
    if not record or fake_hash_password(form.password) != record["hashed_password"]:
        raise HTTPException(400, "用户名或密码不正确")
    return {"access_token": form.username, "token_type": "bearer"}


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    record = fake_users_db.get(token)
    if not record:
        raise HTTPException(401, "无效的认证凭据",
                            headers={"WWW-Authenticate": "Bearer"})
    return User(**record)


@app.get("/users/me", response_model=User)
async def read_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


if __name__ == "__main__":
    client = TestClient(app)
    assert client.post("/token", data={"username": "chenxi",
                                       "password": "wrong"}).status_code == 400
    assert client.post("/token", data={"username": "nobody",
                                       "password": "x"}).status_code == 400
    r = client.post("/token", data={"username": "chenxi", "password": "secret"})
    token = r.json()["access_token"]
    r = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.json()["username"] == "chenxi"
    print("37 OK：密码错/用户不存在均 400，登录后可访问 /users/me")
