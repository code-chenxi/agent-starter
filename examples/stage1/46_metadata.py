# 46-metadata：文档元数据 + 生产关闭文档
from fastapi import FastAPI
from fastapi.testclient import TestClient

tags_metadata = [
    {"name": "agent", "description": "对话与工具调用"},
    {"name": "system", "description": "健康检查等系统接口"},
]

app = FastAPI(
    title="Agent Starter API",
    summary="Mock Agent 演示服务",
    description="## 说明\n- 先调 /token 登录\n- 请求头带 Bearer token",
    version="0.1.0",
    openapi_tags=tags_metadata,
    contact={"name": "维护者", "email": "dev@example.com"},
    license_info={"name": "MIT"},
)


@app.get("/health", tags=["system"], summary="健康检查")
async def health():
    return {"status": "ok"}


@app.get("/old-agent", tags=["agent"], deprecated=True, summary="旧版接口（已废弃）")
async def old_agent():
    return {"detail": "请改用 /agent"}


# 生产版：关闭全部文档入口
prod_app = FastAPI(title="Agent Starter API", docs_url=None,
                   redoc_url=None, openapi_url=None)


@prod_app.get("/health")
async def prod_health():
    return {"status": "ok"}


if __name__ == "__main__":
    client = TestClient(app)
    spec = client.get("/openapi.json").json()
    assert spec["info"]["title"] == "Agent Starter API"
    assert spec["info"]["version"] == "0.1.0"
    assert spec["info"]["contact"]["email"] == "dev@example.com"
    assert any(t["name"] == "agent" for t in spec["tags"])
    assert spec["paths"]["/old-agent"]["get"]["deprecated"] is True
    prod = TestClient(prod_app)
    assert prod.get("/docs").status_code == 404
    assert prod.get("/openapi.json").status_code == 404
    assert prod.get("/health").status_code == 200
    print("46 OK：元数据进 OpenAPI，废弃标记生效，生产版文档全关")
