from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI(title="Mock Agent")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/echo")
def echo() -> dict:
    return {"echo": True}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/health").status_code, c.get("/health").json())
    print(c.post("/echo").json())
    print("unknown path:", c.get("/nope").status_code)
    print("wrong method:", c.delete("/health").status_code)
