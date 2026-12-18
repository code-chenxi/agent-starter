"""阶段2 03：额外状态码 201/204/202。"""
from fastapi import FastAPI, Response, status
from fastapi.testclient import TestClient

app = FastAPI()
DB = {}

@app.post("/sessions", status_code=status.HTTP_201_CREATED)
def create():
    sid = len(DB) + 1
    DB[sid] = {"id": sid}
    return DB[sid]

@app.delete("/sessions/{sid}", status_code=status.HTTP_204_NO_CONTENT)
def delete(sid: int):
    DB.pop(sid, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.post("/jobs", status_code=status.HTTP_202_ACCEPTED)
def submit():
    return {"job_id": "j1", "state": "queued"}

if __name__ == "__main__":
    c = TestClient(app)
    r = c.post("/sessions"); assert r.status_code == 201 and r.json()["id"] == 1
    r = c.delete("/sessions/1"); assert r.status_code == 204 and r.content == b""
    r = c.post("/jobs"); assert r.status_code == 202 and r.json()["state"] == "queued"
    print("03-additional-status-codes OK")
