from typing import Annotated
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/search")
def search(q: Annotated[str, Query(min_length=1, max_length=10, pattern=r"^[a-z ]+$")]):
    return {"q": q}

@app.get("/calls")
def list_calls(tag: Annotated[list[str], Query()] = [], item_query: Annotated[str | None, Query(alias="item-query")] = None):
    return {"tag": tag, "item_query": item_query}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/search", params={"q": "calc"}).json())
    print("too long:", c.get("/search", params={"q": "a" * 11}).status_code)
    print("bad pattern:", c.get("/search", params={"q": "Calc123"}).status_code)
    print(c.get("/calls?tag=calc&tag=search&item-query=hi").json())
