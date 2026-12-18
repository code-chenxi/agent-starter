# 38-security-oauth2-jwt：JWT 签名 token + 真密码哈希（本地假用户）
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
SECRET_KEY = os.environ.get("DEMO_SECRET_KEY", "本地演示密钥-生产从环境变量读")
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return salt.hex() + ":" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, digest_hex = stored.split(":")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                  bytes.fromhex(salt_hex), 100_000)
    return hmac.compare_digest(digest.hex(), digest_hex)


fake_users_db = {"chenxi": {"username": "chenxi", "disabled": False,
                            "hashed_password": hash_password("secret")}}


class User(BaseModel):
    username: str
    disabled: bool = False


def create_access_token(username: str, minutes: int = 30) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    record = fake_users_db.get(form.username)
    if not record or not verify_password(form.password, record["hashed_password"]):
        raise HTTPException(400, "用户名或密码不正确")
    return {"access_token": create_access_token(form.username), "token_type": "bearer"}


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    exc = HTTPException(401, "无效的认证凭据", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except jwt.InvalidTokenError:
        raise exc
    record = fake_users_db.get(username or "")
    if not record:
        raise exc
    return User(**record)


@app.get("/users/me", response_model=User)
async def read_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/token", data={"username": "chenxi", "password": "secret"})
    token = r.json()["access_token"]
    ok = {"Authorization": f"Bearer {token}"}
    assert client.get("/users/me", headers=ok).status_code == 200
    tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    assert client.get("/users/me",
                      headers={"Authorization": f"Bearer {tampered}"}).status_code == 401
    expired = create_access_token("chenxi", minutes=-1)
    assert client.get("/users/me",
                      headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    print("38 OK：JWT 登录可用，篡改与过期 token 均 401")
