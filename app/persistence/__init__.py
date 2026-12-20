"""SQLite persistence for conversations, messages, and Agent tasks."""

from app.persistence.backup import (
    BackupError,
    BackupReport,
    backup_database,
    restore_database,
    verify_database,
)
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
    "BackupError",
    "BackupReport",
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
    "backup_database",
    "restore_database",
    "verify_database",
]
