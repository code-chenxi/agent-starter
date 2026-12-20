"""Typed records returned by the persistence repository."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MessageRole = Literal["system", "user", "assistant", "tool"]
TaskStatus = Literal[
    "pending",
    "running",
    "awaiting_approval",
    "completed",
    "failed",
]
ApprovalStatus = Literal[
    "pending",
    "executing",
    "approved",
    "rejected",
    "failed",
]
ToolOperationStatus = Literal["in_progress", "completed", "failed"]


class ConversationRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class StoredMessage(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime


class AgentTaskRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    request_id: str
    status: TaskStatus
    input_text: str
    output_text: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    steps: list[dict[str, Any]] = Field(default_factory=list)
    usage: dict[str, int] = Field(default_factory=dict)
    model_calls: int = Field(default=0, ge=0)
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class TaskListSummaryRecord(BaseModel):
    """Task summary for the operator task list.

    Deliberately has no ``input_text``, ``output_text``,
    ``error_message``, or ``steps`` field: the list query never
    reads those columns, so a cross-conversation listing cannot
    leak raw tool arguments, tool results, or full input/output
    text.  It carries the outcome metadata an operator scans by:
    status, ``error_code``, token ``usage``, ``model_calls``,
    and the lifecycle timestamps.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    conversation_id: str
    request_id: str
    status: TaskStatus
    error_code: str | None = None
    usage: dict[str, int] = Field(default_factory=dict)
    model_calls: int = Field(default=0, ge=0)
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class ToolApprovalRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    tool_call_id: str
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: ApprovalStatus
    result: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    decided_at: datetime | None = None
    # Audit principal of the approve/reject decision: a token
    # fingerprint when API authentication is enabled, "anonymous"
    # when it is not.  None while pending, for system-terminalized
    # approvals (expiry/interruption), and for rows decided before
    # this column existed.  Never a plaintext credential.
    decided_by: str | None = None


class ApprovalSummaryRecord(BaseModel):
    """Approval metadata safe for conversation export.

    Deliberately has no ``arguments``, ``result``,
    ``error_message``, or ``decided_by`` field: the export query
    never reads those columns, so an exported conversation cannot
    leak approval parameters or the decision audit principal.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    tool_name: str
    status: ApprovalStatus
    error_code: str | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    decided_at: datetime | None = None


class ApprovalListSummaryRecord(BaseModel):
    """Approval summary for the operator approval list.

    Like :class:`ApprovalSummaryRecord` this never carries raw
    tool ``arguments``, the tool ``result``, or ``error_message``:
    the list query does not read those columns.  Unlike the
    export summary it does carry ``tool_call_id`` and the
    ``decided_by`` audit principal, because the list is an
    operator/audit view rather than a portable archive.
    ``decided_by`` is a token fingerprint (or ``"anonymous"``),
    never a plaintext credential; it is None while pending, for
    system-terminalized approvals, and for rows decided before
    the column existed.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    conversation_id: str
    tool_call_id: str
    tool_name: str
    status: ApprovalStatus
    error_code: str | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None
    decided_at: datetime | None = None
    decided_by: str | None = None


class ConversationSnapshot(BaseModel):
    """One consistent read of a conversation and its collections.

    Metadata, the message/task/approval pages, and their totals
    all come from the same database snapshot (see
    ``SQLiteRepository.get_conversation_snapshot``), so a page can
    never disagree with its total and the metadata can never
    predate a lazy approval expiry the read itself triggered.
    ``approvals`` is empty (total 0) when the caller did not ask
    for approval summaries.
    """

    model_config = ConfigDict(from_attributes=True)

    conversation: ConversationRecord
    messages: list[StoredMessage] = Field(default_factory=list)
    messages_total: int = Field(default=0, ge=0)
    tasks: list[AgentTaskRecord] = Field(default_factory=list)
    tasks_total: int = Field(default=0, ge=0)
    approvals: list[ApprovalSummaryRecord] = Field(
        default_factory=list
    )
    approvals_total: int = Field(default=0, ge=0)


class ToolIdempotencyRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    operation_key: str
    tool_name: str
    arguments_json: str
    status: ToolOperationStatus
    result: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
