# 49-testing：迷你 Agent + TestClient 用例（可直接跑，也可 pytest 收集）
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, field_validator

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("text must not be blank")
        return v.strip()


@app.get("/health")
def health():
    return {"status": "ok", "mode": "mock"}


@app.post("/agent")
def agent(req: AgentRequest, token: Annotated[str, Depends(oauth2_scheme)]):
    if req.text.startswith("calc "):
        expr = req.text[5:]
        try:
            return {"tool": "calculator", "result": str(eval(expr, {"__builtins__": {}}))}
        except Exception as e:
            raise HTTPException(422, f"工具执行失败: {e}")
    return {"tool": None, "result": req.text}


client = TestClient(app)
AUTH = {"Authorization": "Bearer demo-token"}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["mode"] == "mock"


def test_agent_calc():
    r = client.post("/agent", json={"text": "calc 12*8+5"}, headers=AUTH)
    assert r.status_code == 200 and r.json()["result"] == "101"


def test_blank_text_rejected():
    r = client.post("/agent", json={"text": "   "}, headers=AUTH)
    assert r.status_code == 422


def test_unauthorized():
    assert client.post("/agent", json={"text": "hi"}).status_code == 401


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print(f"  {name} 通过")
    print("49 OK：健康/正常/校验/未认证四类用例全部通过")
