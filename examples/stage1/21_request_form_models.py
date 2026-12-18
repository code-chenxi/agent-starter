"""清单 阶段1 21-request-form-models：表单模型（把一堆 Form 字段收进 Pydantic 模型）。
运行：.venv-learning/bin/python examples/stage1/21_request_form_models.py
依赖：python-multipart。
"""
from typing import Annotated

from fastapi import FastAPI, Form
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="form-models demo")


class FeedbackForm(BaseModel):
    # extra="forbid"：表单里多传了未声明字段直接 422，防拼写错误被静默吞掉
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=2, max_length=20)
    score: int = Field(ge=1, le=5)
    comment: str = ""
    tags: list[str] = []


# 关键写法：Annotated[模型, Form()]，模型字段即表单字段
@app.post("/feedback")
def feedback(data: Annotated[FeedbackForm, Form()]):
    return data.model_dump()


class LoginForm(BaseModel):
    username: str
    password: str
    remember: bool = False


@app.post("/login")
def login(data: Annotated[LoginForm, Form()]):
    return {"username": data.username, "remember": data.remember}


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/feedback", data={
        "topic": "速度", "score": "5", "tags": ["快", "准"]})
    print("POST /feedback ->", r.status_code, r.json())
    assert r.json() == {"topic": "速度", "score": 5, "comment": "",
                        "tags": ["快", "准"]}

    # 多传未声明字段 -> extra=forbid 拦下
    r = client.post("/feedback", data={"topic": "速度", "score": "5",
                                       "scroe": "4"})
    print("POST /feedback 多传 scroe ->", r.status_code)
    assert r.status_code == 422

    # 校验约束在模型里同样生效
    r = client.post("/feedback", data={"topic": "速度", "score": "9"})
    print("POST /feedback score=9 ->", r.status_code)
    assert r.status_code == 422

    r = client.post("/login", data={"username": "ada", "password": "s3cret",
                                    "remember": "true"})
    print("POST /login ->", r.status_code, r.json())
    assert r.json() == {"username": "ada", "remember": True}
    print("OK 21-request-form-models")
