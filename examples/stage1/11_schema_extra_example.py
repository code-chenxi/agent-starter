from typing import Annotated
from fastapi import Body, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()

class AgentRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"text": "calc 12*8+5", "temperature": 0.7}]})
    text: str = Field(min_length=1, max_length=500, examples=["calc 1+1"])
    temperature: float = Field(0.7, ge=0, le=2)

@app.post("/agent")
def agent(req: Annotated[AgentRequest, Body(openapi_examples={
    "calc": {"summary": "计算类", "value": {"text": "calc 2*3"}},
    "chat": {"summary": "闲聊类", "value": {"text": "你好", "temperature": 1.0}},
})]):
    return {"text": req.text}

if __name__ == "__main__":
    c = TestClient(app)
    spec = c.get("/openapi.json").json()
    schema = spec["components"]["schemas"]["AgentRequest"]
    print("model examples:", schema.get("examples"))
    print(c.post("/agent", json={"text": "calc 2*3"}).json())
