"""FastAPI entry point for the Agent Starter application."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from app.agent.service import AgentService
from app.api.streaming import stream_with_disconnect
from app.core.config import Settings
from app.core.error_handlers import register_error_handlers
from app.core.errors import (
    model_error_spec,
)
from app.models.base import ModelClient, ModelClientError
from app.models.factory import build_model_client
from app.observability.context import get_request_id
from app.observability.middleware import RequestContextMiddleware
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
    application.add_middleware(RequestContextMiddleware)
    register_error_handlers(application)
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
        service = AgentService(
            active_model_client,
            active_tool_registry,
            max_steps=active_settings.max_agent_steps,
        )
        try:
            run_result = await service.run(
                req.text,
                request_id=get_request_id(),
            )
        except ModelClientError as exc:
            logger.warning(
                "Model call failed: mode=%s code=%s",
                active_settings.effective_model_mode,
                exc.code,
            )
            raise model_error_spec(exc).to_http_exception() from None

        error = service.error_for(run_result)
        if error is not None:
            raise error.to_http_exception()
        return service.to_response(run_result)

    @application.post("/agent/stream")
    async def agent_stream(req: AgentRequest, request: Request) -> StreamingResponse:
        service = AgentService(
            active_model_client,
            active_tool_registry,
            max_steps=active_settings.max_agent_steps,
        )
        request_id = get_request_id() or ""
        return StreamingResponse(
            stream_with_disconnect(
                service,
                req.text,
                request,
                request_id=request_id,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    return application
