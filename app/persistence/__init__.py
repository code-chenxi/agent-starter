"""SQLite persistence for conversations, messages, and Agent tasks."""

from app.persistence.models import (
    AgentTaskRecord,
    ApprovalListSummaryRecord,
    ApprovalSummaryRecord,
    ConversationRecord,
    ConversationSnapshot,
    StoredMessage,
    TaskListSummaryRecord,
    ToolApprovalRecord,
    ToolIdempotencyRecord,
)
from app.persistence.repository import (
    ConversationBusyError,
    MAX_PAGINATION_OFFSET,
    PersistenceError,
    SQLiteRepository,
)

__all__ = [
    "MAX_PAGINATION_OFFSET",
    "AgentTaskRecord",
    "ApprovalListSummaryRecord",
    "ApprovalSummaryRecord",
    "ConversationBusyError",
    "ConversationRecord",
    "ConversationSnapshot",
    "PersistenceError",
    "SQLiteRepository",
    "StoredMessage",
    "TaskListSummaryRecord",
    "ToolApprovalRecord",
    "ToolIdempotencyRecord",
]
