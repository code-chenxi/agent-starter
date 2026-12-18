"""清单 阶段1 20-request-forms：表单请求（application/x-www-form-urlencoded）。
运行：.venv-learning/bin/python examples/stage1/20_request_forms.py
依赖：python-multipart（表单解析需要它）。
"""
from typing import Annotated

from fastapi import FastAPI, Form
from fastapi.testclient import TestClient

app = FastAPI(title="forms demo")


# OAuth2 密码模式的登录接口就是表单：username/password 必须是 Form 字段
@app.post("/login")
def login(username: Annotated[str, Form()],
          password: Annotated[str, Form()]):
    # 演示：不做真实校验，真实项目要查库 + 验哈希，绝不回显密码
    return {"username": username, "token_type": "bearer",
            "access_token": f"demo-token-for-{username}"}


# Form 字段同样能带校验与默认值，和 Query/Path 的写法一致
@app.post("/feedback")
def feedback(topic: Annotated[str, Form(min_length=2, max_length=20)],
             score: Annotated[int, Form(ge=1, le=5)],
             comment: Annotated[str, Form()] = ""):
    return {"topic": topic, "score": score, "comment": comment}


if __name__ == "__main__":
    client = TestClient(app)
    # 注意：表单用 data= 发送，不是 json=
    r = client.post("/login", data={"username": "ada", "password": "s3cret"})
    print("POST /login (data=) ->", r.status_code, r.json())
    assert r.status_code == 200 and "s3cret" not in r.text

    # 误用 json= 会 422：Content-Type 对不上，FastAPI 按表单解析不到字段
    r = client.post("/login", json={"username": "ada", "password": "s3cret"})
    print("POST /login (json=, 错误用法) ->", r.status_code)
    assert r.status_code == 422

    r = client.post("/feedback", data={"topic": "速度", "score": "5"})
    print("POST /feedback ->", r.status_code, r.json())
    assert r.json() == {"topic": "速度", "score": 5, "comment": ""}

    r = client.post("/feedback", data={"topic": "速度", "score": "9"})
    print("POST /feedback score=9 ->", r.status_code)
    assert r.status_code == 422  # le=5 校验拦下
    print("OK 20-request-forms")
