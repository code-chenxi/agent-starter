"""阶段2 13：HTTP 基本认证。"""
import secrets
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.testclient import TestClient

app = FastAPI()
security = HTTPBasic()

def auth(cred: HTTPBasicCredentials = Depends(security)):
    ok_user = secrets.compare_digest(cred.username, "admin")
    ok_pw = secrets.compare_digest(cred.password, "s3cret")
    if not (ok_user and ok_pw):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            detail="bad credentials",
                            headers={"WWW-Authenticate": "Basic"})
    return cred.username

@app.get("/panel")
def panel(user: str = Depends(auth)):
    return {"hello": user}

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/panel").status_code == 401
    assert c.get("/panel", auth=("admin", "wrong")).status_code == 401
    r = c.get("/panel", auth=("admin", "s3cret"))
    assert r.status_code == 200 and r.json() == {"hello": "admin"}
    print("13-security-http-basic-auth OK")
