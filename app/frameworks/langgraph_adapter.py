"""LangGraph-backed implementation of the existing Agent execution contract."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Iterable
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from app.agent.loop import SYSTEM_PROMPT
from app.agent.models import AgentEvent, AgentRunResult, ToolExecutionStep
from app.agent.runtime import (
    DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
    DEFAULT_MAX_TOOL_CALLS_PER_TURN,
    DEFAULT_MAX_TOOL_RESULT_CHARS,
    AgentModelCallError,
    add_usage,
    approval_pause_dropped_steps,
    cap_tool_calls,
    chunk_text,
    execute_tool_call,
    log_text_truncated,
    log_tool_calls_dropped_approval_pause,
    log_tool_calls_truncated,
    summarize_arguments,
    tool_call_truncation_notice,
    truncate_text,
    validate_max_tool_argument_chars,
    validate_max_tool_calls_per_turn,
    validate_max_tool_result_chars,
)
from app.models.base import (
    Message,
    ModelClient,
    ModelClientError,
    ModelResponse,
    ModelResponseError,
    ModelUsage,
    ToolCall,
)
from app.observability.context import bind_request_id, get_request_id
from app.observability.logging import log_event
from app.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


class AgentGraphState(TypedDict):
    request_id: str
    messages: list[Message]
    steps: list[ToolExecutionStep]
    model_calls: int
    usage: ModelUsage
    pending_calls: list[ToolCall]
    pending_requested_calls: int
    pending_dropped_calls: int
    truncated_tool_calls: int
    dropped_tool_calls: int
    result: AgentRunResult | None
    events: list[AgentEvent]


class LangGraphAgent:
    def __init__(
        self,
        model_client: ModelClient,
        registry: ToolRegistry,
        *,
        max_steps: int = 6,
        max_tool_calls_per_turn: int = DEFAULT_MAX_TOOL_CALLS_PER_TURN,
        max_tool_result_chars: int = DEFAULT_MAX_TOOL_RESULT_CHARS,
        max_tool_argument_chars: int = DEFAULT_MAX_TOOL_ARGUMENT_CHARS,
        allowed_tools: Iterable[str] | None = None,
    ) -> None:
        if not 1 <= max_steps <= 20:
            raise ValueError("max_steps must be between 1 and 20")
        self.model_client = model_client
        self.registry = registry
        self.max_steps = max_steps
        self.max_tool_calls_per_turn = validate_max_tool_calls_per_turn(
            max_tool_calls_per_turn
        )
        self.max_tool_result_chars = validate_max_tool_result_chars(
            max_tool_result_chars
        )
        self.max_tool_argument_chars = validate_max_tool_argument_chars(
            max_tool_argument_chars
        )
        self.allowed_tools = frozenset(
            registry.names() if allowed_tools is None else allowed_tools
        )
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(AgentGraphState)
        builder.add_node("model", self._model_node)
        builder.add_node("tools", self._tools_node)
        builder.add_node("finalize", self._finalize_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model",
            self._route_after_model,
            {"tools": "tools", "finalize": "finalize"},
        )
        builder.add_conditional_edges(
            "tools",
            self._route_after_tools,
            {"model": "model", "finalize": "finalize"},
        )
        builder.add_edge("finalize", END)
        return builder.compile()

    async def _model_node(self, state: AgentGraphState) -> dict:
        tool_schemas = [
            schema
            for schema in self.registry.schemas()
            if schema.name in self.allowed_tools
        ]
        try:
            response = await self.model_client.generate(
                state["messages"],
                tool_schemas,
            )
            try:
                response = ModelResponse.model_validate(response)
            except ValidationError as exc:
                raise ModelResponseError(
                    "model response validation failed"
                ) from exc
        except ModelClientError as exc:
            # Same accounting as the manual loop: a truncated/
            # filtered call that reported usage still counts.
            model_calls = state["model_calls"]
            usage = state["usage"]
            if exc.usage is not None:
                model_calls += 1
                usage = add_usage(usage, exc.usage)
            raise AgentModelCallError(
                exc,
                request_id=state["request_id"],
                steps=state["steps"],
                model_calls=model_calls,
                usage=usage,
                truncated_tool_calls=state["truncated_tool_calls"],
                dropped_tool_calls=state["dropped_tool_calls"],
            ) from exc

        model_calls = state["model_calls"] + 1
        usage = add_usage(state["usage"], response.usage)
        if response.content is not None:
            bounded_content = truncate_text(
                response.content,
                self.max_tool_result_chars,
                label="model content",
            )
            if len(bounded_content) != len(response.content):
                log_text_truncated(
                    logger,
                    event="agent.model_content.truncated",
                    request_id=state["request_id"],
                    original_chars=len(response.content),
                    limit=self.max_tool_result_chars,
                )
                response = response.model_copy(
                    update={"content": bounded_content}
                )
        if not response.tool_calls:
            result = AgentRunResult(
                request_id=state["request_id"],
                content=response.content,
                steps=state["steps"],
                model_calls=model_calls,
                truncated_tool_calls=state["truncated_tool_calls"],
                dropped_tool_calls=state["dropped_tool_calls"],
                usage=usage,
                stopped_reason="completed",
            )
            return {
                "messages": state["messages"],
                "steps": state["steps"],
                "model_calls": model_calls,
                "usage": usage,
                "pending_calls": [],
                "result": result,
                "events": [],
            }

        kept_calls, dropped_calls = cap_tool_calls(
            response.tool_calls, self.max_tool_calls_per_turn
        )
        if dropped_calls:
            log_tool_calls_truncated(
                logger,
                request_id=state["request_id"],
                requested=len(response.tool_calls),
                limit=self.max_tool_calls_per_turn,
                dropped=dropped_calls,
            )
        assistant_message = Message(
            role="assistant",
            content=response.content,
            # History copies are bounded so oversized arguments
            # are not replayed to the model; the pending calls
            # executed by the tools node keep the complete
            # originals.
            tool_calls=[
                call.model_copy(
                    update={
                        "arguments": summarize_arguments(
                            call.arguments,
                            self.max_tool_argument_chars,
                        )[0]
                    }
                )
                for call in kept_calls
            ],
        )
        return {
            "messages": [*state["messages"], assistant_message],
            "steps": state["steps"],
            "model_calls": model_calls,
            "usage": usage,
            "pending_calls": kept_calls,
            "pending_requested_calls": len(response.tool_calls),
            "pending_dropped_calls": dropped_calls,
            "truncated_tool_calls": (
                state["truncated_tool_calls"] + dropped_calls
            ),
            "result": None,
            "events": [],
        }

    async def _tools_node(self, state: AgentGraphState) -> dict:
        messages = list(state["messages"])
        steps = list(state["steps"])
        events: list[AgentEvent] = []
        approval_pause = False

        dropped_tool_calls = state["dropped_tool_calls"]
        for call_index, call in enumerate(state["pending_calls"]):
            next_step = len(steps) + 1
            events.append(
                AgentEvent(
                    type="tool_call",
                    data={
                        "step": next_step,
                        "tool_call_id": call.id,
                        "tool": call.name,
                        "arguments": summarize_arguments(
                                call.arguments,
                                self.max_tool_argument_chars,
                            )[0],
                    },
                )
            )
            step, tool_message = await execute_tool_call(
                call,
                next_step,
                state["request_id"],
                registry=self.registry,
                allowed_tools=self.allowed_tools,
                logger=logger,
                max_result_chars=self.max_tool_result_chars,
                max_argument_chars=self.max_tool_argument_chars,
            )
            steps.append(step)
            events.append(
                AgentEvent(
                    type="tool_result",
                    data={"step": step.model_dump(mode="json")},
                )
            )
            if step.status == "pending_approval":
                approval_pause = True
                leftover_calls = state["pending_calls"][call_index + 1 :]
                if leftover_calls:
                    dropped_tool_calls += len(leftover_calls)
                    log_tool_calls_dropped_approval_pause(
                        logger,
                        request_id=state["request_id"],
                        calls=leftover_calls,
                    )
                    dropped_steps = approval_pause_dropped_steps(
                        leftover_calls,
                        len(steps) + 1,
                        max_argument_chars=self.max_tool_argument_chars,
                    )
                    for dropped_call, dropped_step in zip(
                        leftover_calls, dropped_steps, strict=True
                    ):
                        events.append(
                            AgentEvent(
                                type="tool_call",
                                data={
                                    "step": dropped_step.step,
                                    "tool_call_id": dropped_call.id,
                                    "tool": dropped_call.name,
                                    "arguments": summarize_arguments(
                                        dropped_call.arguments,
                                        self.max_tool_argument_chars,
                                    )[0],
                                },
                            )
                        )
                        steps.append(dropped_step)
                        events.append(
                            AgentEvent(
                                type="tool_result",
                                data={
                                    "step": dropped_step.model_dump(
                                        mode="json"
                                    )
                                },
                            )
                        )
                break
            messages.append(tool_message)

        if state["pending_dropped_calls"] and not approval_pause:
            messages.append(
                tool_call_truncation_notice(
                    requested=state["pending_requested_calls"],
                    limit=self.max_tool_calls_per_turn,
                    dropped=state["pending_dropped_calls"],
                )
            )

        result: AgentRunResult | None
        if approval_pause:
            result = AgentRunResult(
                request_id=state["request_id"],
                content=None,
                steps=steps,
                model_calls=state["model_calls"],
                truncated_tool_calls=state["truncated_tool_calls"],
                dropped_tool_calls=dropped_tool_calls,
                usage=state["usage"],
                stopped_reason="approval_required",
            )
        elif state["model_calls"] >= self.max_steps:
            result = AgentRunResult(
                request_id=state["request_id"],
                content=None,
                steps=steps,
                model_calls=state["model_calls"],
                truncated_tool_calls=state["truncated_tool_calls"],
                dropped_tool_calls=dropped_tool_calls,
                usage=state["usage"],
                stopped_reason="max_steps",
            )
        else:
            result = None

        return {
            "messages": messages,
            "steps": steps,
            "dropped_tool_calls": dropped_tool_calls,
            "pending_calls": [],
            "pending_requested_calls": 0,
            "pending_dropped_calls": 0,
            "result": result,
            "events": events,
        }

    async def _finalize_node(self, state: AgentGraphState) -> dict:
        result = state["result"]
        if result is None:
            raise RuntimeError("LangGraph reached finalize without a result")
        self._log_finished(result)
        events: list[AgentEvent] = []

        if result.stopped_reason == "completed":
            for chunk in chunk_text(result.content or ""):
                events.append(AgentEvent(type="token", data={"text": chunk}))
            events.append(
                AgentEvent(
                    type="done",
                    data={
                        "ok": True,
                        "result": result.model_dump(mode="json"),
                    },
                )
            )
        elif result.stopped_reason == "approval_required":
            events.append(
                AgentEvent(
                    type="done",
                    data={
                        "ok": True,
                        "status": "approval_required",
                        "result": result.model_dump(mode="json"),
                    },
                )
            )
        else:
            events.append(
                AgentEvent(
                    type="done",
                    data={
                        "ok": False,
                        "reason": "max_steps",
                        "result": result.model_dump(mode="json"),
                    },
                )
            )
        return {"events": events}

    @staticmethod
    def _route_after_model(state: AgentGraphState) -> str:
        return "tools" if state["pending_calls"] else "finalize"

    @staticmethod
    def _route_after_tools(state: AgentGraphState) -> str:
        return "finalize" if state["result"] is not None else "model"

    def _log_finished(self, result: AgentRunResult) -> None:
        log_event(
            logger,
            logging.INFO,
            "agent.run.finished",
            request_id=result.request_id,
            stopped_reason=result.stopped_reason,
            model_calls=result.model_calls,
            tool_steps=len(result.steps),
        )

    async def run(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AgentRunResult:
        final_result: AgentRunResult | None = None
        try:
            async for event in self.stream(text, request_id=request_id):
                if event.type == "done":
                    final_result = AgentRunResult.model_validate(
                        event.data["result"]
                    )
        except AgentModelCallError as exc:
            raise exc.error from exc
        if final_result is None:
            raise RuntimeError("LangGraph stream ended without a result")
        return final_result

    async def stream(
        self,
        text: str,
        *,
        request_id: str | None = None,
    ) -> AsyncIterator[AgentEvent]:
        # Bind the run's request id around graph execution so
        # model/tool logs inside graph nodes correlate, as in
        # the manual loop; restored on finish/failure/close.
        active_request_id = request_id or get_request_id() or uuid4().hex
        with bind_request_id(active_request_id):
            inner = self._stream(text, active_request_id)
            try:
                async for event in inner:
                    yield event
            finally:
                await inner.aclose()

    async def _stream(
        self,
        text: str,
        active_request_id: str,
    ) -> AsyncIterator[AgentEvent]:
        yield AgentEvent(
            type="status",
            data={
                "stage": "started",
                "request_id": active_request_id,
                "max_steps": self.max_steps,
                "max_tool_calls_per_turn": self.max_tool_calls_per_turn,
            },
        )
        initial_state: AgentGraphState = {
            "request_id": active_request_id,
            "messages": [
                Message(role="system", content=SYSTEM_PROMPT),
                Message(role="user", content=text),
            ],
            "steps": [],
            "model_calls": 0,
            "usage": ModelUsage(),
            "pending_calls": [],
            "pending_requested_calls": 0,
            "pending_dropped_calls": 0,
            "truncated_tool_calls": 0,
            "dropped_tool_calls": 0,
            "result": None,
            "events": [],
        }
        graph_stream = self.graph.astream(
            initial_state,
            stream_mode="updates",
        )
        try:
            async for update in graph_stream:
                for patch in update.values():
                    if not isinstance(patch, dict):
                        continue
                    for event in patch.get("events", []):
                        if isinstance(event, AgentEvent):
                            yield event
        except asyncio.CancelledError:
            log_event(
                logger,
                logging.INFO,
                "agent.run.cancelled",
                request_id=active_request_id,
                orchestrator="langgraph",
            )
            raise
        finally:
            close_stream = getattr(graph_stream, "aclose", None)
            if close_stream is not None:
                await close_stream()
