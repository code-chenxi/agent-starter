"""阶段2 17：子应用挂载（本地模拟拼装）。"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

sub = FastAPI(title="vehicle-sim")

@sub.get("/ping")
def sub_ping():
    return {"from": "sub"}

app = FastAPI(title="main")

@app.get("/ping")
def main_ping():
    return {"from": "main"}

app.mount("/vehicle", sub)

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/ping").json() == {"from": "main"}
    assert c.get("/vehicle/ping").json() == {"from": "sub"}
    assert c.get("/vehicle/openapi.json").json()["info"]["title"] == "vehicle-sim"
    assert "/vehicle/ping" not in c.get("/openapi.json").json()["paths"]
    print("17-sub-applications OK")
