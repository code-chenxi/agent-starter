from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: list[Message]
    tags: set[str] = set()
    scores: dict[str, float] = {}

@app.post("/chat")
def chat(req: ChatRequest):
    return {"count": len(req.messages), "first_role": req.messages[0].role,
            "tags": sorted(req.tags), "scores": req.scores}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/chat", json={"messages": [{"role": "user", "content": "hi"}],
          "tags": ["a", "a", "b"], "scores": {"calc": "0.9"}}).json())
    r = c.post("/chat", json={"messages": [{"role": "user", "content": "hi"}, {"role": "user"}]})
    print("nested bad:", r.status_code, r.json()["detail"][0]["loc"])
