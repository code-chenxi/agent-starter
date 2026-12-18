"""FastAPI 版 mock Agent：无需 API Key。

运行：uvicorn app:app --reload
试：  curl -X POST localhost:8000/agent -H 'content-type: application/json' \
        -d '{"text": "calc 12*8+5"}'
"""
import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator

from agent_tools import TOOLS, mock_llm

app = FastAPI(title="Mock Agent")
logger = logging.getLogger(__name__)

TOOL_EXECUTION_FAILED_CODE = "TOOL_EXECUTION_FAILED"
TOOL_EXECUTION_FAILED_MESSAGE = "工具执行失败，请检查输入后重试"


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls,value:str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value

class ToolCall(BaseModel):
    tool: str | None
    args: dict = Field(default_factory=dict)

@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": "mock", "tools": sorted(TOOLS)}


@app.post("/agent")
def agent(req: AgentRequest) -> dict:
    # 1) 模型（这里是 mock）只负责决定调哪个工具、传什么参数
    try:
        call = ToolCall.model_validate(mock_llm(req.text.strip()))
    except ValidationError:
        raise HTTPException(status_code=422, detail="模型输出结构不合法")
    if not call.tool:
        return {"tool": None, "args": {}, "result": call.args.get("reply", "")}

    # 2) 永远校验模型给的工具名，不能盲信模型输出
    fn = TOOLS.get(call.tool)
    if fn is None:
        raise HTTPException(status_code=422, detail=f"未知工具: {call.tool}")

    # 3) 真正执行工具的是你的代码；失败要有兜底，不让接口崩
    try:
        result = fn(**call.args)
    except Exception:
        logger.exception("工具执行失败: tool=%s", call.tool)
        raise HTTPException(
            status_code=422,
            detail={
                "code": TOOL_EXECUTION_FAILED_CODE,
                "message": TOOL_EXECUTION_FAILED_MESSAGE,
            },
        ) from None
    return {"tool": call.tool, "args": call.args, "result": result}
