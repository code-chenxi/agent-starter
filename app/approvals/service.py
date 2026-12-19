"""Execute or reject pending high-risk tool calls after human review."""

from __future__ import annotations

from time import perf_counter

from app.core.errors import agent_step_error_spec
from app.persistence import (
    AgentTaskRecord,
    SQLiteRepository,
    ToolApprovalRecord,
)
from app.tools.registry import ToolArgumentsError, ToolRegistry


class ApprovalNotFoundError(Exception):
    pass


class ApprovalService:
    def __init__(
        self,
        repository: SQLiteRepository,
        registry: ToolRegistry,
    ) -> None:
        self.repository = repository
        self.registry = registry

    def approve(
        self,
        approval_id: str,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        approval, claimed = self.repository.claim_approval(approval_id)
        if approval is None:
            raise ApprovalNotFoundError(approval_id)

        if claimed:
            started = perf_counter()
            status = "approved"
            result: str | None = None
            error_code: str | None = None
            error_message: str | None = None
            try:
                result = self.registry.execute(
                    approval.tool_name,
                    approval.arguments,
                )
            except Exception as exc:
                status = "failed"
                spec = agent_step_error_spec(
                    "TOOL_ARGUMENTS_INVALID"
                    if isinstance(exc, ToolArgumentsError)
                    else "TOOL_EXECUTION_FAILED"
                )
                error_code = spec.code
                error_message = spec.message

            approval = self.repository.finish_approval(
                approval_id,
                status=status,
                result=result,
                error_code=error_code,
                error_message=error_message,
            )
            assert approval is not None
            task = self.repository.get_task(approval.task_id)
            assert task is not None

            if status == "approved":
                duration_ms = round((perf_counter() - started) * 1000, 3)
                steps = [
                    *task.steps,
                    {
                        "step": len(task.steps) + 1,
                        "tool_call_id": approval.tool_call_id,
                        "tool": approval.tool_name,
                        "arguments": approval.arguments,
                        "status": "completed",
                        "result": result,
                        "error_code": None,
                        "error_message": None,
                        "duration_ms": duration_ms,
                    },
                ]
                self.repository.add_message(
                    task.conversation_id,
                    "assistant",
                    result or "",
                )
                self.repository.complete_task(
                    task.id,
                    output_text=result or "",
                    steps=steps,
                    usage=task.usage,
                    model_calls=task.model_calls,
                )
            else:
                self.repository.fail_task(
                    task.id,
                    error_code=error_code or "TOOL_EXECUTION_FAILED",
                    error_message=error_message or "approved tool failed",
                    steps=task.steps,
                    usage=task.usage,
                    model_calls=task.model_calls,
                )
            approval = self.repository.get_approval(approval_id)
            assert approval is not None

        return approval, self.repository.get_task(approval.task_id)

    def reject(
        self,
        approval_id: str,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        approval, changed = self.repository.reject_approval(approval_id)
        if approval is None:
            raise ApprovalNotFoundError(approval_id)

        task = self.repository.get_task(approval.task_id)
        if task is not None and changed:
            task = self.repository.fail_task(
                task.id,
                error_code="TOOL_APPROVAL_REJECTED",
                error_message="User rejected the pending tool action",
                steps=task.steps,
                usage=task.usage,
                model_calls=task.model_calls,
            )
        return approval, task
