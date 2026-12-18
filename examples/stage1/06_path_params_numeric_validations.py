from typing import Annotated
from fastapi import FastAPI, Path, Query
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/calls/{call_id}")
def get_call(call_id: Annotated[int, Path(gt=0, title="调用记录 ID")]):
    return {"call_id": call_id}

@app.get("/list")
def list_calls(limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"limit": limit}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/calls/5").json())
    print("zero id:", c.get("/calls/0").status_code)
    print("negative id:", c.get("/calls/-3").status_code)
    print(c.get("/list?limit=100").json(), "over limit:", c.get("/list?limit=101").status_code)
