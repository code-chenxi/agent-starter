"""FastAPI entry point for the Agent Starter application."""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.core.config import Settings
from app.tools.builtin import TOOLS, mock_llm

logger = logging.getLogger(__name__)

TOOL_EXECUTION_FAILED_CODE = "TOOL_EXECUTION_FAILED"
TOOL_EXECUTION_FAILED_MESSAGE = "工具执行失败，请检查输入后重试"

MODEL_OUTPUT_INVALID_CODE = "MODEL_OUTPUT_INVALID"
MODEL_OUTPUT_INVALID_MESSAGE = "模型输出结构不合法"


class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class ToolCall(BaseModel):
    tool: str | None
    args: dict = Field(default_factory=dict)


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings.from_env()
    application = FastAPI(title="Agent Starter", version="0.2.0")
    application.state.settings = active_settings

    @application.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "mode": active_settings.effective_model_mode,
            "tools": sorted(TOOLS),
        }

    @application.post("/agent")
    async def agent(req: AgentRequest) -> dict:
        try:
            call = ToolCall.model_validate(mock_llm(req.text))
        except ValidationError:
            raise HTTPException(
                status_code=422,
                detail=MODEL_OUTPUT_INVALID_MESSAGE,
            ) from None

        if not call.tool:
            reply = call.args.get("reply", "")
            return {
                "tool": None,
                "args": {},
                "result": reply,
            }

        fn = TOOLS.get(call.tool)
        if fn is None:
            raise HTTPException(status_code=422, detail=f"未知工具: {call.tool}")

        try:
            result = fn(**call.args)
        except Exception:
            logger.exception("Tool execution failed: tool=%s", call.tool)
            raise HTTPException(
                status_code=422,
                detail={
                    "code": TOOL_EXECUTION_FAILED_CODE,
                    "message": TOOL_EXECUTION_FAILED_MESSAGE,
                },
            ) from None

        return {
            "tool": call.tool,
            "args": call.args,
            "result": result,
        }

    return application
