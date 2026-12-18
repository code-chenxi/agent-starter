"""阶段2 14：直接使用 Request（webhook 验签模拟）。"""
import hashlib
import hmac
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

app = FastAPI()
SECRET = b"webhook-secret"

@app.post("/webhook")
async def webhook(request: Request):
    raw = await request.body()                       # 原始字节验签
    expect = hmac.new(SECRET, raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(request.headers.get("x-signature", ""), expect):
        raise HTTPException(401, detail="bad signature")
    data = await request.json()
    return {"received": data, "from": request.client.host}

@app.get("/items/{item_id}", name="item-detail")
def detail(item_id: int, request: Request):
    return {"id": item_id, "self": str(request.url_for("item-detail", item_id=item_id))}

if __name__ == "__main__":
    c = TestClient(app)
    body = b'{"event": "done"}'
    sig = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
    r = c.post("/webhook", content=body,
               headers={"x-signature": sig, "content-type": "application/json"})
    assert r.status_code == 200 and r.json()["received"] == {"event": "done"}
    assert c.post("/webhook", content=body).status_code == 401
    assert "/items/7" in c.get("/items/7").json()["self"]
    print("14-using-request-directly OK")
