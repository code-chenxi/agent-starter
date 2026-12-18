from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI(title="Mock Agent", version="0.1.0")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

if __name__ == "__main__":
    c = TestClient(app)
    spec = c.get("/openapi.json").json()
    print("title:", spec["info"]["title"], "| version:", spec["info"]["version"])
    print("paths:", list(spec["paths"].keys()))
    print("docs status:", c.get("/docs").status_code)
    print("redoc status:", c.get("/redoc").status_code)
