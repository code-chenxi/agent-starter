"""阶段2 12：OAuth2 作用域（本地模拟发 token）。"""
import jwt
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from fastapi.testclient import TestClient

SECRET = "demo-secret"
app = FastAPI()
oauth2 = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={"items:read": "读", "items:write": "写"})

def get_user(scopes: SecurityScopes, token: str = Depends(oauth2)):
    try:
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, detail="bad token",
                            headers={"WWW-Authenticate": "Bearer"})
    for s in scopes.scopes:
        if s not in payload.get("scopes", []):
            raise HTTPException(403, detail=f"need scope {s}")
    return payload["sub"]

@app.get("/items")
def read_items(user: str = Security(get_user, scopes=["items:read"])):
    return {"user": user, "items": []}

@app.post("/items")
def write_items(user: str = Security(get_user, scopes=["items:write"])):
    return {"user": user, "created": True}

def make_token(scopes):
    return jwt.encode({"sub": "chenxi", "scopes": scopes}, SECRET, algorithm="HS256")

if __name__ == "__main__":
    c = TestClient(app)
    read_only = {"Authorization": f"Bearer {make_token(['items:read'])}"}
    assert c.get("/items", headers=read_only).status_code == 200
    assert c.post("/items", headers=read_only).status_code == 403   # 权限不够
    assert c.get("/items").status_code == 401                        # 没登录
    print("12-security-oauth2-scopes OK")
