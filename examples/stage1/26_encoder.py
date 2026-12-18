"""清单 阶段1 26-encoder：JSON 编码器 jsonable_encoder。
运行：.venv-learning/bin/python examples/stage1/26_encoder.py
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="encoder demo")


class Task(BaseModel):
    id: uuid.UUID
    title: str
    created_at: datetime
    price: Decimal
    tags: set[str]


# 模拟 NoSQL/文档型存储：只能存 JSON 兼容类型，存之前先编码
fake_db: dict[str, dict] = {}


@app.post("/tasks/")
def create_task(title: str):
    task = Task(id=uuid.uuid4(), title=title,
                created_at=datetime.now(timezone.utc),
                price=Decimal("19.90"), tags={"work", "urgent"})
    # jsonable_encoder 把 UUID/datetime/Decimal/set/模型 递归转成 JSON 兼容类型
    stored = jsonable_encoder(task)
    fake_db[stored["id"]] = stored
    return stored


@app.get("/tasks/{task_id}")
def get_task(task_id: str):
    return fake_db.get(task_id, {"detail": "not found"})


if __name__ == "__main__":
    # 先看编码前后的类型变化
    raw = {"when": datetime(2026, 12, 18, 9, 30, tzinfo=timezone.utc),
           "id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
           "amount": Decimal("3.14"), "tags": {"b", "a"},
           "nested": {"ok": True}}
    encoded = jsonable_encoder(raw)
    print("编码前类型 ->", {k: type(v).__name__ for k, v in raw.items()})
    print("编码后 ->", encoded)
    assert encoded["when"].startswith("2026-12-18T09:30")
    assert encoded["id"] == "12345678-1234-5678-1234-567812345678"
    assert encoded["amount"] == 3.14
    assert sorted(encoded["tags"]) == ["a", "b"]

    client = TestClient(app)
    r = client.post("/tasks/?title=写周报")
    print("POST /tasks/ ->", r.status_code, r.json())
    body = r.json()
    assert isinstance(body["id"], str) and isinstance(body["created_at"], str)
    # 存进 fake_db 的已经是纯 JSON 类型，可直接 json.dumps
    import json
    json.dumps(fake_db)
    print("fake_db 可直接 json.dumps，条数 ->", len(fake_db))
    print("OK 26-encoder")
