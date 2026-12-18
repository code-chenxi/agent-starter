# 42-bigger-applications：两个 APIRouter 模拟分模块（真项目各挪一个文件）
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient


async def verify_token(x_token: str = Header()):
    if x_token != "demo-token":
        raise HTTPException(400, "X-Token 头不正确")


users = APIRouter(prefix="/users", tags=["users"],
                  dependencies=[Depends(verify_token)],
                  responses={404: {"description": "用户不存在"}})
items = APIRouter(prefix="/items", tags=["items"],
                  dependencies=[Depends(verify_token)])


@users.get("/me")
async def read_me():
    return {"username": "chenxi"}


@items.get("/")
async def list_items():
    return [{"name": "键盘"}, {"name": "鼠标"}]


app = FastAPI()
app.include_router(users)
app.include_router(items)


@app.get("/health")  # 组装层保留的公开接口，不挂令牌依赖
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    client = TestClient(app)
    good = {"X-Token": "demo-token"}
    assert client.get("/users/me", headers=good).json() == {"username": "chenxi"}
    assert len(client.get("/items/", headers=good).json()) == 2
    assert client.get("/users/me").status_code == 422  # 缺 X-Token 头
    assert client.get("/items/", headers={"X-Token": "wrong"}).status_code == 400
    assert client.get("/health").status_code == 200
    print("42 OK：两组 router 前缀/共享依赖生效，/health 公开")
