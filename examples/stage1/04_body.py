from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class AgentRequest(BaseModel):
    text: str
    temperature: float = 0.7

@app.post("/agent")
def agent(req: AgentRequest):
    return {"text": req.text, "temperature": req.temperature, "sent": req.model_dump(exclude_unset=True)}

@app.put("/sessions/{session_id}")
def update(session_id: int, req: AgentRequest, notify: bool = False):
    return {"session_id": session_id, "notify": notify, "text": req.text}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/agent", json={"text": "calc 1+1"}).json())
    print(c.post("/agent", json={"text": "hi", "temperature": "0.2"}).json())
    print("missing text:", c.post("/agent", json={}).status_code)
    print(c.put("/sessions/3?notify=true", json={"text": "new"}).json())
