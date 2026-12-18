from typing import Annotated
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/whoami")
def whoami(user_agent: Annotated[str | None, Header()] = None,
           x_request_id: Annotated[str | None, Header()] = None,
           x_token: Annotated[list[str] | None, Header()] = None):
    return {"user_agent": user_agent, "x_request_id": x_request_id, "x_token": x_token}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/whoami", headers={"User-Agent": "demo-client", "X-Request-Id": "req-001"}).json())
    print(c.get("/whoami", headers=[("X-Token", "a"), ("X-Token", "b")]).json())
