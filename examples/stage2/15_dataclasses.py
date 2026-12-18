"""阶段2 15：dataclass 支持。"""
from dataclasses import dataclass, field
from fastapi import FastAPI
from fastapi.testclient import TestClient

@dataclass
class Item:
    name: str
    price: float = 0.0
    tags: list[str] = field(default_factory=list)

@dataclass
class Order:
    items: list[Item]

app = FastAPI()

@app.post("/items", response_model=Item)
def create(item: Item):
    return item

@app.post("/orders")
def create_order(order: Order):
    return {"count": len(order.items), "total": sum(i.price for i in order.items)}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.post("/items", json={"name": "a", "price": 1.5})
    assert r.json() == {"name": "a", "price": 1.5, "tags": []}
    assert c.post("/items", json={"price": "x"}).status_code == 422
    r = c.post("/orders", json={"items": [{"name": "a", "price": 2},
                                          {"name": "b", "price": 3}]})
    assert r.json() == {"count": 2, "total": 5.0}
    print("15-dataclasses OK")
