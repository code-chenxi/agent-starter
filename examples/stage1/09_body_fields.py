from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500, description="用户输入", examples=["calc 12*8+5"])
    temperature: float = Field(0.7, ge=0, le=2)
    tags: list[str] = Field(default_factory=list)

@app.post("/agent")
def agent(req: AgentRequest):
    req.tags.append("seen")
    return req.model_dump()

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/agent", json={"text": "hi"}).json())
    print(c.post("/agent", json={"text": "hi2"}).json())  # tags 不共享, 仍只有 seen
    print("empty text:", c.post("/agent", json={"text": ""}).status_code)
    print("bad temperature:", c.post("/agent", json={"text": "x", "temperature": 3}).status_code)
