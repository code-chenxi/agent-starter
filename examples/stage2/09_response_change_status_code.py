"""阶段2 09：运行时修改状态码（upsert）。"""
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

app = FastAPI()
DB = {}

@app.put("/items/{item_id}", responses={201: {"description": "新建"}})
def upsert(item_id: int, name: str, response: Response):
    if item_id not in DB:
        response.status_code = 201
    DB[item_id] = {"id": item_id, "name": name}
    return DB[item_id]

if __name__ == "__main__":
    c = TestClient(app)
    r = c.put("/items/1", params={"name": "a"})
    assert r.status_code == 201 and r.json()["name"] == "a"
    r = c.put("/items/1", params={"name": "b"})
    assert r.status_code == 200 and r.json()["name"] == "b"
    print("09-response-change-status-code OK")
