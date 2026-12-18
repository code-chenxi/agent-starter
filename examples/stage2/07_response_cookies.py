"""阶段2 07：响应 Cookie。"""
from fastapi import Cookie, FastAPI, Response
from fastapi.testclient import TestClient

app = FastAPI()

@app.post("/login")
def login(response: Response):
    response.set_cookie("session", "s-123", httponly=True,
                        samesite="lax", max_age=3600)
    return {"ok": True}

@app.get("/me")
def me(session: str | None = Cookie(default=None)):
    return {"session": session}

@app.post("/logout")
def logout(response: Response):
    response.delete_cookie("session")
    return {"ok": True}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.post("/login")
    assert "session=s-123" in r.headers["set-cookie"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert c.get("/me").json() == {"session": "s-123"}   # 客户端自动带回
    c.post("/logout")
    assert c.get("/me").json() == {"session": None}
    print("07-response-cookies OK")
