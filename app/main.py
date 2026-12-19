"""FastAPI entry point for the Agent Starter application."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from app.core.config import Settings
from app.core.errors import (
    TOOL_EXECUTION_FAILED,
    model_error_spec,
    tool_error_spec,
)
from app.models.base import Message, ModelClient, ModelClientError
from app.models.factory import build_model_client
from app.tools.registry import ToolRegistry, build_default_registry

logger = logging.getLogger(__name__)

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


def create_app(
    settings: Settings | None = None,
    *,
    model_client: ModelClient | None = None,
    tool_registry: ToolRegistry | None = None,
) -> FastAPI:
    active_settings = settings or Settings.from_env()
    active_model_client = model_client or build_model_client(active_settings)
    active_tool_registry = tool_registry or build_default_registry()
    application = FastAPI(title="Agent Starter", version="0.2.0")
    application.state.settings = active_settings
    application.state.model_client = active_model_client
    application.state.tool_registry = active_tool_registry

    @application.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "mode": active_settings.effective_model_mode,
            "tools": active_tool_registry.names(),
        }

    @application.post("/agent")
    async def agent(req: AgentRequest) -> dict:
        try:
            response = await active_model_client.generate(
                [Message(role="user", content=req.text)],
                active_tool_registry.schemas(),
            )
        except ModelClientError as exc:
            logger.warning(
                "Model call failed: mode=%s code=%s",
                active_settings.effective_model_mode,
                exc.code,
            )
            raise model_error_spec(exc).to_http_exception() from None

        if not response.tool_calls:
            reply = response.content or ""
            return {
                "tool": None,
                "args": {},
                "result": reply,
            }

        call = response.tool_calls[0]

        try:
            result = active_tool_registry.execute(call.name, call.arguments)
        except Exception as exc:
            known_error = tool_error_spec(exc)
            if known_error is not None:
                raise known_error.to_http_exception() from None
            logger.exception("Tool execution failed: tool=%s", call.name)
            raise TOOL_EXECUTION_FAILED.to_http_exception() from None

        return {
            "tool": call.name,
            "args": call.arguments,
            "result": result,
        }

    return application
