"""阶段2 10：高级依赖——工厂 / 类依赖 / yield。"""
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

app = FastAPI()
EVENTS = []

def require_role(role: str):
    def checker(x_role: str = "guest"):
        if x_role != role:
            raise HTTPException(403, detail="forbidden")
        return x_role
    return checker

class Pagination:
    def __init__(self, skip: int = 0, limit: int = 20):
        self.skip, self.limit = skip, limit

def get_db():
    EVENTS.append("open")
    try:
        yield "db-session"
    finally:
        EVENTS.append("close")

@app.get("/items")
def items(page: Pagination = Depends(), db: str = Depends(get_db)):
    return {"skip": page.skip, "limit": page.limit, "db": db}

@app.delete("/admin", dependencies=[Depends(require_role("admin"))])
def admin():
    return {"ok": True}

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/items", params={"skip": 5, "limit": 2}).json() == \
        {"skip": 5, "limit": 2, "db": "db-session"}
    assert EVENTS == ["open", "close"]
    assert c.delete("/admin").status_code == 403
    assert c.delete("/admin", params={"x_role": "admin"}).status_code == 200
    print("10-advanced-dependencies OK")
