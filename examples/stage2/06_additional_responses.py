"""阶段2 06：额外响应定义。"""
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class Message(BaseModel):
    detail: str

class Item(BaseModel):
    id: int
    name: str

@app.get("/items/{item_id}", response_model=Item,
         responses={404: {"model": Message, "description": "找不到"},
                    429: {"model": Message}})
def get_item(item_id: int):
    if item_id != 1:
        raise HTTPException(404, detail="item not found")
    return {"id": 1, "name": "demo"}

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/items/1").json() == {"id": 1, "name": "demo"}
    r = c.get("/items/9"); assert r.status_code == 404
    assert r.json() == {"detail": "item not found"}
    spec = c.get("/openapi.json").json()
    resp = spec["paths"]["/items/{item_id}"]["get"]["responses"]
    assert "404" in resp and "429" in resp and "200" in resp
    print("06-additional-responses OK")
