"""Execute or reject pending high-risk tool calls after human review."""

from __future__ import annotations

import hashlib
import json
from time import perf_counter

from app.core.errors import agent_step_error_spec
from app.persistence import (
    AgentTaskRecord,
    SQLiteRepository,
    ToolApprovalRecord,
)
from app.tools.registry import (
    ToolArgumentsError,
    ToolRegistry,
    ToolTimeoutError,
)


class ApprovalNotFoundError(Exception):
    pass


def _execution_failure(exc: Exception) -> tuple[str, str]:
    spec = agent_step_error_spec(
        "TOOL_ARGUMENTS_INVALID"
        if isinstance(exc, ToolArgumentsError)
        else "TOOL_EXECUTION_FAILED"
    )
    if isinstance(exc, ToolTimeoutError):
        spec = agent_step_error_spec("TOOL_TIMEOUT")
    return spec.code, spec.message


class ApprovalService:
    def __init__(
        self,
        repository: SQLiteRepository,
        registry: ToolRegistry,
    ) -> None:
        self.repository = repository
        self.registry = registry

    async def approve(
        self,
        approval_id: str,
    ) -> tuple[ToolApprovalRecord, AgentTaskRecord | None]:
        approval, claimed = self.repository.claim_approval(approval_id)
        if approval is None:
            raise ApprovalNotFoundError(approval_id)

        if not claimed:
            if approval.status == "pending":
                approval = (
                    self.repository.fail_stale_approval(
                        approval_id,
                        error_code="TOOL_APPROVAL_STALE",
                        error_message=(
                            "task is no longer awaiting approval"
                        ),
                    )
                    or approval
                )
            return approval, self.repository.get_task(approval.task_id)

        started = perf_counter()
        status = "approved"
        result: str | None = None
        error_code: str | None = None
        error_message: str | None = None
        try:
            spec = self.registry.get(approval.tool_name)
            if spec.side_effect:
                result, error_code, error_message = await self._execute_once(
                    approval,
                )
                if error_code is not None:
                    status = "failed"
            else:
                result = await self.registry.execute_async(
                    approval.tool_name,
                    approval.arguments,
                )
        except Exception as exc:
            status = "failed"
            error_code, error_message = _execution_failure(exc)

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

    async def _execute_once(
        self,
        approval: ToolApprovalRecord,
    ) -> tuple[str | None, str | None, str | None]:
        arguments_json = json.dumps(
            approval.arguments,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        digest = hashlib.sha256(arguments_json.encode("utf-8")).hexdigest()
        operation_key = f"{approval.tool_name}:{digest}"
        record, claimed = self.repository.claim_tool_operation(
            operation_key,
            approval.tool_name,
            arguments_json,
        )
        if not claimed:
            if record.status == "completed":
                return record.result, None, None
            if record.status == "failed":
                return (
                    None,
                    record.error_code or "TOOL_EXECUTION_FAILED",
                    record.error_message or "side effect previously failed",
                )
            return (
                None,
                "TOOL_OPERATION_IN_PROGRESS",
                "an identical side effect is already in progress",
            )

        try:
            result = await self.registry.execute_async(
                approval.tool_name,
                approval.arguments,
            )
        except Exception as exc:
            error_code, error_message = _execution_failure(exc)
            self.repository.finish_tool_operation(
                operation_key,
                status="failed",
                error_code=error_code,
                error_message=error_message,
            )
            return None, error_code, error_message

        self.repository.finish_tool_operation(
            operation_key,
            status="completed",
            result=result,
        )
        return result, None, None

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
