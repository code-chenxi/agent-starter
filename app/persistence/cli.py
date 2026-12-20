"""Command-line entry point: ``python -m app.persistence``.

Subcommands:

- ``backup`` / ``verify`` / ``restore`` — verified database
  backup and restore, implemented in
  :mod:`app.persistence.backup`, which documents the overwrite
  and path-safety policies.
- ``prune`` — opt-in retention pruning of terminal tasks,
  approvals, and messages, implemented in
  :mod:`app.persistence.retention` on top of the repository
  sweep.  ``--days`` is required and explicit; ``--dry-run``
  reports exact counts and deletes nothing.

Every subcommand prints one JSON object on success and exits 0;
classified failures print ``error: ...`` on stderr and exit 1;
argument errors exit 2 (argparse).  The default database for
``backup``/``restore``/``prune`` is ``$AGENT_DATABASE_PATH`` or
``data/agent.db``, matching service configuration.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping, Sequence

from app.persistence.backup import (
    BackupError,
    _default_database_path,
    backup_database,
    restore_database,
    verify_database,
)
from app.persistence.repository import validate_retention_days
from app.persistence.retention import RetentionError, prune_database


def _retention_days_argument(text: str) -> int:
    """argparse type for ``--days``: same gate as the sweep."""
    try:
        return validate_retention_days(int(text))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.persistence",
        description=(
            "Back up, verify, restore, and prune the agent "
            "SQLite database. Backup and prune are safe while "
            "the service runs; restore over the service "
            "database requires stopping the service first."
        ),
    )
    subparsers = parser.add_subparsers(
        dest="command", required=True
    )

    backup = subparsers.add_parser(
        "backup",
        help="write a verified standalone backup file",
        description=(
            "Snapshot the database with the SQLite online "
            "backup API (safe while the service runs), verify "
            "the snapshot, and atomically place it at the "
            "destination with owner-only permissions."
        ),
    )
    backup.add_argument(
        "destination", help="path of the backup file to create"
    )
    backup.add_argument(
        "--database",
        help=(
            "source database path "
            "(default: $AGENT_DATABASE_PATH or data/agent.db)"
        ),
    )
    backup.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing destination file",
    )

    verify = subparsers.add_parser(
        "verify",
        help="verify a standalone backup file without modifying it",
        description=(
            "Run integrity_check and foreign_key_check and "
            "confirm the required tables are present."
        ),
    )
    verify.add_argument("backup", help="path of the backup file")

    restore = subparsers.add_parser(
        "restore",
        help="restore a verified backup over the database",
        description=(
            "Verify the backup, then atomically replace the "
            "target database with it. Stop the service first: "
            "a target with -wal/-shm/-journal sidecars or a "
            "held write lock is refused even with --force."
        ),
    )
    restore.add_argument("backup", help="path of the backup file")
    restore.add_argument(
        "--database",
        help=(
            "target database path "
            "(default: $AGENT_DATABASE_PATH or data/agent.db)"
        ),
    )
    restore.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing target database",
    )

    prune = subparsers.add_parser(
        "prune",
        help="delete terminal history older than --days",
        description=(
            "Delete terminal tasks (with their approvals), "
            "terminal approvals whose task is terminal, and "
            "messages in idle conversations, when strictly "
            "older than --days. Active/pending work, "
            "conversation rows, and idempotency records are "
            "never deleted. Safe while the service runs; "
            "deletion is irreversible, so check --dry-run "
            "counts and take a backup first."
        ),
    )
    prune.add_argument(
        "--days",
        required=True,
        type=_retention_days_argument,
        help=(
            "retention period in days (1-3650); rows strictly "
            "older than this are deleted"
        ),
    )
    prune.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "report the exact counts a real run would delete "
            "and delete nothing"
        ),
    )
    prune.add_argument(
        "--database",
        help=(
            "database path "
            "(default: $AGENT_DATABASE_PATH or data/agent.db)"
        ),
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    source_env = os.environ if env is None else env
    try:
        if args.command == "backup":
            report = backup_database(
                args.database or _default_database_path(source_env),
                args.destination,
                force=args.force,
            )
        elif args.command == "verify":
            report = verify_database(args.backup)
        elif args.command == "restore":
            report = restore_database(
                args.backup,
                args.database or _default_database_path(source_env),
                force=args.force,
            )
        else:
            report = prune_database(
                args.database or _default_database_path(source_env),
                args.days,
                dry_run=args.dry_run,
            )
    except (BackupError, RetentionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report.as_dict(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
