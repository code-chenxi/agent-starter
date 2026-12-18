from typing import Annotated
from fastapi import Body, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class AgentRequest(BaseModel):
    text: str

class User(BaseModel):
    name: str

@app.post("/run")
def run(req: AgentRequest, user: User, importance: Annotated[int, Body(ge=1, le=5)] = 3):
    return {"text": req.text, "user": user.name, "importance": importance}

@app.post("/single")
def single(req: Annotated[AgentRequest, Body(embed=True)]):
    return {"text": req.text}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/run", json={"req": {"text": "hi"}, "user": {"name": "chenxi"}, "importance": 5}).json())
    print("flat body rejected:", c.post("/run", json={"text": "hi", "name": "x"}).status_code)
    print(c.post("/single", json={"req": {"text": "yo"}}).json())
