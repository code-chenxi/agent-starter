"""Operator-facing retention pruning for terminal history.

The sweep itself lives in
:meth:`SQLiteRepository.prune_terminal_history`, which documents
exactly what is prunable and the safety boundaries (active and
pending work, conversations, and idempotency records are never
deleted).  This module is the file-level wrapper the CLI uses:
it refuses unusable database paths before opening anything, so
a typo can neither create a fresh empty database and report a
reassuring zero nor stamp the agent schema into some other
SQLite file, and it packages the outcome as a report.

Unlike restore, pruning is safe while the service runs: the
repository selects and deletes in one immediate transaction
and never touches active rows.  ``dry_run`` reports the exact
counts a real run at that moment would delete and modifies
nothing.  Deletion is irreversible — run ``--dry-run`` first,
and take a backup (``python -m app.persistence backup``) if
the history might still be needed.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.persistence.backup import (
    REQUIRED_TABLES,
    BackupError,
    _connect,
    _normalized,
    _require_source_file,
)
from app.persistence.repository import (
    PersistenceError,
    SQLiteRepository,
    validate_retention_days,
)


class RetentionError(Exception):
    """Classified retention-prune failure.

    Messages name the path the operator supplied and the policy
    that refused the operation; database content is never
    echoed.
    """


@dataclass(frozen=True)
class PruneReport:
    """Outcome of a retention prune (or dry run)."""

    database: str
    retention_days: int
    cutoff: str
    dry_run: bool
    counts: dict[str, int]

    def as_dict(self) -> dict[str, object]:
        return {
            "action": "prune",
            "database": self.database,
            "retention_days": self.retention_days,
            "cutoff": self.cutoff,
            "dry_run": self.dry_run,
            # In a dry run these are the counts a real run at
            # that moment would delete; nothing was deleted.
            "counts": dict(self.counts),
        }


def _require_agent_database(path: Path) -> None:
    """Refuse a file that is not already an agent database.

    Checked before the repository opens the file, because the
    repository creates the schema on open: without this guard,
    pointing prune at an unrelated SQLite file would modify it
    and then report zero deletions.  The connection is
    read-write (never creating the file: ``mode=rw``) so a live
    WAL database whose schema is not yet checkpointed is still
    recognized.
    """
    try:
        connection = _connect(path, mode="rw")
    except BackupError as exc:
        raise RetentionError(str(exc)) from exc
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    except sqlite3.Error as exc:
        raise RetentionError(
            f"database could not be read: {path}"
        ) from exc
    finally:
        connection.close()
    missing = [table for table in REQUIRED_TABLES if table not in tables]
    if missing:
        raise RetentionError(
            f"database is missing required table(s) "
            f"{', '.join(missing)}; not an agent database: {path}"
        )


def prune_database(
    path: str | Path,
    retention_days: int,
    *,
    dry_run: bool = False,
) -> PruneReport:
    """Prune terminal history older than ``retention_days``.

    ``:memory:``, directories, missing files, non-SQLite files,
    and databases missing required tables are refused without
    creating or modifying anything.  A symlink path is followed
    (pruning modifies in place, unlike restore's replace), so
    the operator's named path is the database pruned.
    """
    try:
        days = validate_retention_days(retention_days)
    except ValueError as exc:
        raise RetentionError(str(exc)) from exc
    try:
        resolved = _normalized(path, role="database")
        _require_source_file(resolved, role="database")
    except BackupError as exc:
        raise RetentionError(str(exc)) from exc
    _require_agent_database(resolved)
    # One clock reading for both the reported cutoff and the
    # selection, so the report describes the sweep that ran.
    now = datetime.now(timezone.utc)
    repository = SQLiteRepository(resolved)
    try:
        counts = repository.prune_terminal_history(
            days,
            dry_run=dry_run,
            now=now,
        )
    except PersistenceError as exc:
        raise RetentionError(
            f"retention prune failed; nothing was deleted: "
            f"{resolved}"
        ) from exc
    finally:
        repository.close()
    return PruneReport(
        database=str(resolved),
        retention_days=days,
        cutoff=(now - timedelta(days=days)).isoformat(),
        dry_run=dry_run,
        counts=counts,
    )
