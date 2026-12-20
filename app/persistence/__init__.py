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
    MAX_PAGINATION_OFFSET,
    MAX_RETENTION_DAYS,
    ConversationBusyError,
    PersistenceError,
    SQLiteRepository,
    validate_retention_days,
)
from app.persistence.retention import (
    PruneReport,
    RetentionError,
    prune_database,
)

__all__ = [
    "MAX_PAGINATION_OFFSET",
    "MAX_RETENTION_DAYS",
    "BackupError",
    "BackupReport",
    "PruneReport",
    "RetentionError",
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
    "prune_database",
    "restore_database",
    "validate_retention_days",
    "verify_database",
]
