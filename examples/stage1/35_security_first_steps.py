# 35-security-first-steps：OAuth2 密码模式骨架（假 token，仅演示流程）
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.testclient import TestClient

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    # 本节不验密码，用户名直接当 token——真实项目绝不能这样
    return {"access_token": form.username, "token_type": "bearer"}


@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}


if __name__ == "__main__":
    client = TestClient(app)
    assert client.get("/items/").status_code == 401  # 没带头被拦
    r = client.post("/token", data={"username": "chenxi", "password": "whatever"})
    assert r.status_code == 200, r.text
    token = r.json()["access_token"]
    r = client.get("/items/", headers={"Authorization": f"Bearer {token}"})
    assert r.json() == {"token": "chenxi"}
    print("35 OK：401 拦截 -> 表单登录 -> 带 Bearer 头访问成功")
