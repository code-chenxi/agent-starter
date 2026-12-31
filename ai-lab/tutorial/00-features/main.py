"""阶段 1 · FastAPI 特性：一次声明，校验与文档自动生成。

运行：python ai-lab/tutorial/00-features/main.py
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}


def main() -> None:
    client = TestClient(app)
    assert client.get("/items/3", params={"q": "x"}).json() == {
        "item_id": 3,
        "q": "x",
    }
    # 类型声明自动校验：非整数路径参数返回 422。
    assert client.get("/items/abc").status_code == 422
    # OpenAPI 文档自动生成。
    spec = client.get("/openapi.json").json()
    assert "/items/{item_id}" in spec["paths"]
    print("断言通过")


if __name__ == "__main__":
    main()
