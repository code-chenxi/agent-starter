"""FastAPI 版 mock Agent：无需 API Key。

运行：uvicorn app:app --reload
试：  curl -X POST localhost:8000/agent -H 'content-type: application/json' \
        -d '{"text": "calc 12*8+5"}'
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from agent_tools import TOOLS, mock_llm

app = FastAPI(title="Mock Agent")


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls,value:str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": "mock", "tools": sorted(TOOLS)}


@app.post("/agent")
def agent(req: AgentRequest) -> dict:
    # 1) 模型（这里是 mock）只负责决定调哪个工具、传什么参数
    call = mock_llm(req.text.strip())
    if not call["tool"]:
        return {"tool": None, "args": {}, "result": call["args"]["reply"]}

    # 2) 永远校验模型给的工具名，不能盲信模型输出
    fn = TOOLS.get(call["tool"])
    if fn is None:
        return {"tool": call["tool"], "args": call["args"], "result": f"未知工具: {call['tool']}"}

    # 3) 真正执行工具的是你的代码；失败要有兜底，不让接口崩
    try:
        result = fn(**call["args"])
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"工具执行失败: {e}")
    return {"tool": call["tool"], "args": call["args"], "result": result}
