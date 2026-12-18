"""阶段2 08：响应头。"""
import uuid
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/chat", responses={200: {"headers": {
    "X-RateLimit-Remaining": {"description": "剩余配额"}}}})
def chat(response: Response):
    response.headers["X-Request-Id"] = uuid.uuid4().hex[:8]
    response.headers["X-RateLimit-Remaining"] = "99"
    response.headers["Cache-Control"] = "no-store"
    return {"reply": "hi"}

@app.get("/download")
def download(response: Response):
    response.headers["Content-Disposition"] = "attachment; filename=report.csv"
    return {"ok": True}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.get("/chat")
    assert r.headers["x-ratelimit-remaining"] == "99"
    assert len(r.headers["x-request-id"]) == 8
    assert "report.csv" in c.get("/download").headers["content-disposition"]
    print("08-response-headers OK")
