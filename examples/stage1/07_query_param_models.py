from typing import Annotated, Literal
from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()

class PageParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "tool"] = "created_at"
    keyword: str | None = None

@app.get("/calls")
def list_calls(params: Annotated[PageParams, Query()]):
    return params.model_dump()

if __name__ == "__main__":
    c = TestClient(app)
    print(c.get("/calls").json())
    print(c.get("/calls?limit=5&keyword=calc").json())
    print("unknown param:", c.get("/calls?limt=5").status_code)
    print("bad order_by:", c.get("/calls?order_by=nope").status_code)
