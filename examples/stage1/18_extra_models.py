"""清单 阶段1 18-extra-models：额外模型（入参/出参/存库分离、继承、Union 响应）。
运行：.venv-learning/bin/python examples/stage1/18_extra_models.py
"""
from typing import Literal, Union

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="extra-models demo")


# 基类放公共字段，子类各加自己的字段，避免三处重复写 username/email
class UserBase(BaseModel):
    username: str
    email: str  # 真项目可用 EmailStr（需 email-validator），这里不引入额外依赖
    full_name: str | None = None


class UserIn(UserBase):
    password: str  # 只出现在入参，绝不能回显


class UserOut(UserBase):
    pass  # 出参没有 password，response_model 会把多余字段过滤掉


class UserInDB(UserBase):
    hashed_password: str  # 存库的是哈希，不是明文


def fake_hash(raw: str) -> str:
    return "hashed:" + raw[::-1]  # 演示用，真实项目用 pwdlib/argon2 等慢哈希


@app.post("/users/", response_model=UserOut)
def create_user(user: UserIn) -> UserInDB:
    # 函数实际返回带 hashed_password 的对象，但对外只暴露 UserOut 的字段
    return UserInDB(**user.model_dump(exclude={"password"}),
                    hashed_password=fake_hash(user.password))


# Union 响应：同一个接口按数据返回两种结构之一
class Cat(BaseModel):
    pet_type: Literal["cat"] = "cat"
    meows: int


class Dog(BaseModel):
    pet_type: Literal["dog"] = "dog"
    barks: float


@app.get("/pets/{pet_id}", response_model=Union[Cat, Dog])
def get_pet(pet_id: str):
    if pet_id == "whiskers":
        return {"pet_type": "cat", "meows": 3}
    return {"pet_type": "dog", "barks": 1.5}


# response_model=list[UserOut]：列表响应同样逐项过滤
@app.get("/users/", response_model=list[UserOut])
def list_users():
    return [
        {"username": "ada", "email": "ada@example.com", "hashed_password": "x"},
        {"username": "lin", "email": "lin@example.com", "password": "secret"},
    ]


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/users/", json={
        "username": "ada", "email": "ada@example.com",
        "full_name": "Ada L", "password": "s3cret"})
    print("POST /users/ ->", r.status_code, r.json())
    assert r.status_code == 200
    assert "password" not in r.json() and "hashed_password" not in r.json()

    print("GET /pets/whiskers ->", client.get("/pets/whiskers").json())
    print("GET /pets/rex ->", client.get("/pets/rex").json())
    assert client.get("/pets/whiskers").json() == {"pet_type": "cat", "meows": 3}
    assert client.get("/pets/rex").json() == {"pet_type": "dog", "barks": 1.5}

    users = client.get("/users/").json()
    print("GET /users/ ->", users)
    assert all("password" not in u and "hashed_password" not in u for u in users)
    print("OK 18-extra-models")
