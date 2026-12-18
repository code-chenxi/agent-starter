from typing import Annotated
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class TraceHeaders(BaseModel):
    x_request_id: str | None = None
    user_agent: str | None = None
    x_client_version: str | None = None

@app.get("/ping")
def ping(headers: Annotated[TraceHeaders, Header()]):
    return headers.model_dump()

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/ping").json())
    print(c.get("/ping", headers={"X-Request-Id": "r1", "User-Agent": "demo", "X-Client-Version": "1.2"}).json())
