"""清单 阶段1 34-security：安全总览（OAuth2 / HTTP Bearer / API Key 三种方案形态）。
运行：.venv-learning/bin/python examples/stage1/34_security.py
说明：本节只认形态与选型，登录发 token 在 35 节起、JWT 在 38 节。
"""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import APIKeyHeader, HTTPBearer, OAuth2PasswordBearer
from fastapi.testclient import TestClient

app = FastAPI(title="security-overview demo")

# 方案一 OAuth2 密码模式：tokenUrl 指向登录接口，文档里出现 Authorize 按钮
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# 方案二 HTTP Bearer：只认 Authorization: Bearer <token>，不绑定登录流程
bearer_scheme = HTTPBearer()

# 方案三 API Key：自定义请求头，适合服务间调用
api_key_scheme = APIKeyHeader(name="X-API-Key")


def check_token(token: str) -> dict:
    # 演示校验：真实项目验 JWT 签名/查库（38 节），这里只认一个演示 token
    if token != "demo-token":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid token",
            headers={"WWW-Authenticate": "Bearer"})
    return {"user": "ada"}


@app.get("/me/oauth2")
def me_oauth2(token: Annotated[str, Depends(oauth2_scheme)]):
    return check_token(token)


@app.get("/me/bearer")
def me_bearer(cred: Annotated[object, Depends(bearer_scheme)]):
    # HTTPBearer 注入的是 HTTPAuthorizationCredentials，token 在 .credentials
    return check_token(cred.credentials)


@app.get("/me/api-key")
def me_api_key(key: Annotated[str, Depends(api_key_scheme)]):
    if key != "demo-key":
        raise HTTPException(status_code=401, detail="invalid api key")
    return {"user": "service"}


# Security() 与 Depends() 类似，但可声明 scopes（权限范围），进阶章节展开
@app.get("/admin")
def admin(token: Annotated[str, Security(oauth2_scheme, scopes=["admin"])]):
    return check_token(token)


if __name__ == "__main__":
    client = TestClient(app)
    auth = {"Authorization": "Bearer demo-token"}

    r = client.get("/me/oauth2", headers=auth)
    print("GET /me/oauth2 带 token ->", r.status_code, r.json())
    assert r.status_code == 200

    # 无 token：OAuth2 方案自动 401 并带 WWW-Authenticate
    r = client.get("/me/oauth2")
    print("GET /me/oauth2 无 token ->", r.status_code,
          r.headers.get("www-authenticate"))
    assert r.status_code == 401

    r = client.get("/me/bearer", headers=auth)
    print("GET /me/bearer 带 token ->", r.status_code, r.json())
    assert r.status_code == 200
    assert client.get("/me/bearer").status_code in (401, 403)

    r = client.get("/me/api-key", headers={"X-API-Key": "demo-key"})
    print("GET /me/api-key 带 key ->", r.status_code, r.json())
    assert r.status_code == 200
    assert client.get("/me/api-key").status_code in (401, 403)

    # OpenAPI 里应登记三种 security scheme，文档据此生成授权 UI
    spec = client.get("/openapi.json").json()
    schemes = spec["components"]["securitySchemes"]
    print("securitySchemes ->", {k: v["type"] for k, v in schemes.items()})
    assert len(schemes) == 3
    print("OK 34-security")
