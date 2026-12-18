"""阶段2 11：安全进阶——APIKeyHeader + 可选 Bearer。"""
import os
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader, HTTPBearer
from fastapi.testclient import TestClient

os.environ.setdefault("DEMO_API_KEY", "test-key-123")
app = FastAPI()
api_key = APIKeyHeader(name="X-API-Key")
bearer = HTTPBearer(auto_error=False)

def check_key(key: str = Security(api_key)):
    if key != os.environ["DEMO_API_KEY"]:
        raise HTTPException(401, detail="bad api key",
                            headers={"WWW-Authenticate": "ApiKey"})
    return key

@app.get("/private", dependencies=[Depends(check_key)])
def private():
    return {"secret": 42}

@app.get("/maybe")
def maybe(cred=Security(bearer)):
    return {"user": cred.credentials if cred else "anonymous"}

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/private").status_code == 401       # 缺 header 先被方案拦下
    assert c.get("/private", headers={"X-API-Key": "wrong"}).status_code == 401
    assert c.get("/private", headers={"X-API-Key": "test-key-123"}).status_code == 200
    assert c.get("/maybe").json() == {"user": "anonymous"}
    r = c.get("/maybe", headers={"Authorization": "Bearer abc"})
    assert r.json() == {"user": "abc"}
    print("11-security OK")
