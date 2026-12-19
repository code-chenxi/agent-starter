"""Application service that runs the Agent Loop and shapes public results."""

from __future__ import annotations

from app.agent.loop import AgentLoop
from app.agent.models import AgentRunResult
from app.core.errors import (
    AGENT_MAX_STEPS_EXCEEDED,
    ErrorSpec,
    agent_step_error_spec,
)
from app.models.base import ModelClient
from app.tools.registry import ToolRegistry


class AgentService:
    def __init__(
        self,
        model_client: ModelClient,
        registry: ToolRegistry,
        *,
        max_steps: int = 6,
    ) -> None:
        self.loop = AgentLoop(
            model_client,
            registry,
            max_steps=max_steps,
        )

    async def run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        return await self.loop.run(text, request_id=request_id)

    @staticmethod
    def error_for(run: AgentRunResult) -> ErrorSpec | None:
        for step in run.steps:
            if step.error_code:
                return agent_step_error_spec(step.error_code)
        if run.stopped_reason == "max_steps":
            return AGENT_MAX_STEPS_EXCEEDED
        return None

    @staticmethod
    def to_response(run: AgentRunResult) -> dict:
        last_step = run.steps[-1] if run.steps else None
        return {
            "request_id": run.request_id,
            "tool": last_step.tool if last_step and last_step.status == "completed" else None,
            "args": (
                last_step.arguments
                if last_step and last_step.status == "completed"
                else {}
            ),
            "result": run.content or "",
            "steps": [step.model_dump() for step in run.steps],
            "model_calls": run.model_calls,
            "usage": run.usage.model_dump(),
        }
