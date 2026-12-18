"""阶段2 05：自定义响应 CSVResponse。"""
import csv
import io
from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

class CSVResponse(Response):
    media_type = "text/csv; charset=utf-8"
    def render(self, content) -> bytes:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(content[0].keys()))
        writer.writeheader()
        writer.writerows(content)
        return buf.getvalue().encode("utf-8")

app = FastAPI()

@app.get("/report", response_class=CSVResponse)
def report():
    return [{"model": "deepseek", "score": 90}, {"model": "mock", "score": 60}]

@app.get("/normal")
def normal():
    return {"still": "json"}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.get("/report")
    assert r.headers["content-type"].startswith("text/csv")
    assert "model,score" in r.text and "deepseek,90" in r.text
    assert c.get("/normal").json() == {"still": "json"}
    print("05-custom-response OK")
