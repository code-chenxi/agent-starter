"""Verified SQLite backup, restore, and verification CLI.

The service keeps everything in one SQLite file, so operators need
a supported way to copy it that a plain ``cp`` cannot provide:
copying a live WAL database by hand can miss uncheckpointed
``-wal`` content or capture a torn state, and nothing checks that
the copy is intact -- or even an agent database -- before it is
put in place.  This module is that path:

- ``backup`` uses the SQLite online backup API, so it is safe
  while the service is running.  The snapshot lands in a
  temporary file in the destination directory, is verified there,
  and only then atomically placed at the destination.
- ``verify`` checks a standalone backup file without modifying
  it: ``PRAGMA integrity_check``, ``PRAGMA foreign_key_check``,
  and the required application tables.
- ``restore`` verifies the backup before touching the target,
  restores through the backup API into a temporary file,
  re-verifies it, and atomically replaces the target.

Overwrite policy is explicit and fail-closed.  An existing
destination or target is refused without ``force``.  Even with
``force``, restoring over a target that still has ``-wal``,
``-shm``, or ``-journal`` sidecars is refused: those mean the
service is still running or did not close cleanly, and replacing
the file under a live process would leave it writing to the old
inode while the restored file sits ignored.  Stop the service
first; a clean close checkpoints and removes the sidecars.  The
same sidecar guard protects a ``force`` backup destination, and
an exclusive-lock probe catches a target another connection is
actively writing.  These checks are guardrails, not a lock held
across the replace, so stopping the service remains required --
they exist to catch the common mistake, not to make a live
restore safe.

Path safety: ``:memory:``, directories, missing sources,
non-SQLite files, databases missing required tables,
destination-equals-source (including hard links), and symlink
destinations/targets are all refused.  A failed backup or
restore leaves no partial file behind and never modifies the
existing destination or target.  Backup and restored files are
owner-only (``0600``) regardless of umask, because they contain
full conversation history and tool arguments.

This is not a forensic salvage tool: if the source database is
corrupt, verification of the snapshot fails and no backup file
is produced, rather than blessing a damaged copy as a backup.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

# Tables every agent database must carry.  Column-level checks are
# deliberately absent: older backups may predate later columns
# (``expires_at``, ``operation_key``, ``decided_by``), and the
# repository migrates those on open, so requiring them here would
# refuse restorable backups.
REQUIRED_TABLES: tuple[str, ...] = (
    "conversations",
    "messages",
    "agent_tasks",
    "tool_approvals",
    "tool_idempotency",
)

SQLITE_HEADER = b"SQLite format 3\x00"
SIDECAR_SUFFIXES: tuple[str, ...] = ("-wal", "-shm", "-journal")
DEFAULT_DATABASE_PATH = "data/agent.db"


class BackupError(Exception):
    """Classified backup/restore/verify failure.

    Messages name the paths the operator supplied and the policy
    that refused the operation; database content is never echoed.
    """


@dataclass(frozen=True)
class BackupReport:
    """Outcome of a successful backup, restore, or verify."""

    action: str
    source: str
    destination: str | None
    size_bytes: int
    tables: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "action": self.action,
            "source": self.source,
            "destination": self.destination,
            "size_bytes": self.size_bytes,
            "integrity": "ok",
            "tables": list(self.tables),
        }


def _normalized(path: str | Path, *, role: str) -> Path:
    """Expand and absolutize an operator-supplied path.

    The final component is not symlink-resolved: destinations and
    targets refuse symlinks outright, and sources are compared by
    inode, so resolving here would only hide what was asked for.
    """
    text = str(path).strip()
    if not text:
        raise BackupError(f"{role} path must not be blank")
    if text == ":memory:":
        raise BackupError(
            f"{role} path must be a database file, not :memory:"
        )
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in text):
        raise BackupError(
            f"{role} path must not contain control characters"
        )
    expanded = Path(text).expanduser()
    if not expanded.is_absolute():
        expanded = Path.cwd() / expanded
    return Path(os.path.normpath(expanded))


def _require_source_file(path: Path, *, role: str) -> None:
    if not os.path.lexists(path):
        raise BackupError(f"{role} does not exist: {path}")
    if path.is_dir():
        raise BackupError(f"{role} is a directory: {path}")
    if not path.is_file():
        raise BackupError(f"{role} is not a regular file: {path}")
    try:
        with path.open("rb") as handle:
            header = handle.read(len(SQLITE_HEADER))
    except OSError as exc:
        raise BackupError(f"{role} cannot be read: {path}") from exc
    if header != SQLITE_HEADER:
        raise BackupError(f"{role} is not a SQLite database: {path}")


def _sidecars(path: Path) -> list[Path]:
    return [
        Path(f"{path}{suffix}")
        for suffix in SIDECAR_SUFFIXES
        if os.path.lexists(f"{path}{suffix}")
    ]


def _require_standalone(path: Path, *, role: str) -> None:
    """Refuse a would-be backup file that still has WAL sidecars.

    A backup produced by this module is a single standalone file.
    A ``-wal``/``-journal`` next to the file means it was copied
    from a live database and may be missing committed content
    that only exists in the sidecar, so restoring from it could
    silently roll back.  ``-shm`` alone carries no data and is
    ignored here.
    """
    present = [
        sidecar
        for sidecar in _sidecars(path)
        if sidecar.name.endswith(("-wal", "-journal"))
    ]
    if present:
        names = ", ".join(sidecar.name for sidecar in present)
        raise BackupError(
            f"{role} is not a standalone backup file "
            f"(sidecar present: {names}); create backups with "
            f"'python -m app.persistence backup' instead of "
            f"copying a live database file: {path}"
        )


def _require_destination(
    destination: Path,
    *,
    source: Path,
    force: bool,
    role: str,
) -> None:
    if destination.is_symlink():
        raise BackupError(
            f"{role} is a symlink; refusing to replace through "
            f"it, name the real path instead: {destination}"
        )
    if destination.is_dir():
        raise BackupError(f"{role} is a directory: {destination}")
    if os.path.lexists(destination):
        if not destination.is_file():
            raise BackupError(
                f"{role} is not a regular file: {destination}"
            )
        try:
            same = os.path.samefile(source, destination)
        except OSError:
            same = False
        if same or destination == source:
            raise BackupError(
                f"{role} is the same file as the source; "
                f"refusing to overwrite it: {destination}"
            )
        if not force:
            raise BackupError(
                f"{role} already exists; pass --force to "
                f"overwrite it: {destination}"
            )
        present = _sidecars(destination)
        if present:
            names = ", ".join(sidecar.name for sidecar in present)
            raise BackupError(
                f"{role} has SQLite sidecars ({names}), so the "
                f"database is still open or was not closed "
                f"cleanly; stop the service first (a clean close "
                f"checkpoints and removes them), or move the "
                f"database and its sidecars aside before "
                f"restoring over it: {destination}"
            )
    elif destination == source:
        raise BackupError(
            f"{role} is the same path as the source; refusing "
            f"to overwrite it: {destination}"
        )


def _connect(path: Path, *, mode: str) -> sqlite3.Connection:
    # mode=rw / mode=ro: never create a missing file as a side
    # effect of backing up, verifying, or probing a lock.  The
    # read-only form is also immutable: it is only used for
    # standalone files (verified backups and snapshots), where
    # there is no -wal content to recover, and a plain read-only
    # open of a WAL-mode file would create -wal/-shm sidecars
    # next to the very backup being verified.
    query = "mode=ro&immutable=1" if mode == "ro" else f"mode={mode}"
    uri = f"file:{quote(str(path))}?{query}"
    try:
        connection = sqlite3.connect(uri, uri=True, timeout=5)
    except sqlite3.Error as exc:
        raise BackupError(f"cannot open database: {path}") from exc
    connection.execute("PRAGMA busy_timeout=5000")
    return connection


def _verify_connection(
    connection: sqlite3.Connection, *, path: Path, role: str
) -> tuple[str, ...]:
    try:
        integrity = [
            row[0]
            for row in connection.execute("PRAGMA integrity_check")
        ]
        if integrity != ["ok"]:
            raise BackupError(
                f"{role} failed integrity_check: {path}"
            )
        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()
        if violations:
            raise BackupError(
                f"{role} failed foreign_key_check "
                f"({len(violations)} violation(s)): {path}"
            )
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    except sqlite3.Error as exc:
        raise BackupError(
            f"{role} could not be verified: {path}"
        ) from exc
    missing = [table for table in REQUIRED_TABLES if table not in tables]
    if missing:
        raise BackupError(
            f"{role} is missing required table(s) "
            f"{', '.join(missing)}; not an agent database: {path}"
        )
    return REQUIRED_TABLES


def verify_database(path: str | Path) -> BackupReport:
    """Verify a standalone backup file without modifying it."""
    resolved = _normalized(path, role="backup")
    _require_source_file(resolved, role="backup")
    _require_standalone(resolved, role="backup")
    connection = _connect(resolved, mode="ro")
    try:
        tables = _verify_connection(
            connection, path=resolved, role="backup"
        )
    finally:
        connection.close()
    return BackupReport(
        action="verify",
        source=str(resolved),
        destination=None,
        size_bytes=resolved.stat().st_size,
        tables=tables,
    )


def _probe_not_locked(path: Path, *, role: str) -> None:
    """Refuse a target another connection is actively writing.

    ``BEGIN EXCLUSIVE`` with no busy wait fails immediately if a
    writer holds the database.  An idle open connection does not
    hold the lock, which is why the sidecar check (WAL databases
    keep ``-wal``/``-shm`` while open) is the primary guard and
    this probe only narrows the window.
    """
    if not os.path.lexists(path):
        return
    try:
        with path.open("rb") as handle:
            header = handle.read(len(SQLITE_HEADER))
    except OSError:
        return
    if header != SQLITE_HEADER:
        # Not a database file, so no connection can be writing
        # to it as one; overwriting it under --force is the
        # operator's explicit intent.
        return
    connection = _connect(path, mode="rw")
    try:
        connection.execute("PRAGMA busy_timeout=0")
        try:
            connection.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc).lower():
                # A corrupt target is exactly what restore
                # --force exists to replace; only a held write
                # lock refuses the overwrite.
                return
            raise BackupError(
                f"{role} is locked by another connection; stop "
                f"the service before overwriting it: {path}"
            ) from exc
        except sqlite3.Error:
            return
        connection.rollback()
    finally:
        connection.close()


def _fsync_file(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _fsync_directory(path: Path) -> None:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _snapshot_to_destination(
    *,
    source: Path,
    destination: Path,
    force: bool,
    role: str,
    action: str,
    source_mode: str,
) -> BackupReport:
    """Copy ``source`` to ``destination`` via the backup API.

    Shared by backup and restore: the only difference is which
    side is the live database.  The snapshot is verified in a
    temporary file in the destination directory and atomically
    placed only on success, so a failure never leaves a partial
    destination and never modifies an existing one.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
    )
    os.close(descriptor)
    temp_path = Path(temp_name)
    try:
        # mkstemp already creates 0600; state it explicitly so the
        # guarantee does not depend on that implementation detail.
        os.chmod(temp_path, 0o600)
        source_connection = _connect(source, mode=source_mode)
        try:
            destination_connection = sqlite3.connect(temp_path)
            try:
                source_connection.backup(destination_connection)
                # The snapshot inherits the source journal mode.
                # Convert it back to rollback journaling so the
                # result is a single standalone file: a WAL-mode
                # backup would sprout -wal/-shm sidecars on
                # every open and fail the standalone check this
                # module applies before restore.  The repository
                # re-enables WAL when it opens a restored file.
                mode_row = destination_connection.execute(
                    "PRAGMA journal_mode=DELETE"
                ).fetchone()
                if mode_row is None or mode_row[0] != "delete":
                    raise BackupError(
                        f"{action} could not finalize a "
                        f"standalone database file: {destination}"
                    )
            finally:
                destination_connection.close()
        except sqlite3.Error as exc:
            raise BackupError(
                f"{action} failed while copying the database: "
                f"{source}"
            ) from exc
        finally:
            source_connection.close()
        # Verify the artifact itself, not the source: what matters
        # is that the file being placed is intact and complete.
        verify_connection = _connect(temp_path, mode="ro")
        try:
            tables = _verify_connection(
                verify_connection,
                path=destination,
                role=f"{action} result",
            )
        finally:
            verify_connection.close()
        _fsync_file(temp_path)
        if force:
            # Re-check immediately before replacing to narrow the
            # window where a service could have (re)opened the
            # target after the first check.
            _require_destination(
                destination, source=source, force=force, role=role
            )
            _probe_not_locked(destination, role=role)
            os.replace(temp_path, destination)
        else:
            # link(2) fails if the destination appeared since the
            # check, so the no-overwrite policy holds under races
            # instead of silently clobbering via replace.
            try:
                os.link(temp_path, destination)
            except FileExistsError as exc:
                raise BackupError(
                    f"{role} already exists; pass --force to "
                    f"overwrite it: {destination}"
                ) from exc
            temp_path.unlink()
        _fsync_directory(destination.parent)
    except BaseException:
        for leftover in (temp_path, *_sidecars(temp_path)):
            try:
                leftover.unlink()
            except OSError:
                pass
        raise
    return BackupReport(
        action=action,
        source=str(source),
        destination=str(destination),
        size_bytes=destination.stat().st_size,
        tables=tables,
    )


def backup_database(
    source: str | Path,
    destination: str | Path,
    *,
    force: bool = False,
) -> BackupReport:
    """Back up a (possibly live) database to a verified file."""
    resolved_source = _normalized(source, role="source database")
    resolved_destination = _normalized(
        destination, role="backup destination"
    )
    _require_source_file(resolved_source, role="source database")
    _require_destination(
        resolved_destination,
        source=resolved_source,
        force=force,
        role="backup destination",
    )
    return _snapshot_to_destination(
        source=resolved_source,
        destination=resolved_destination,
        force=force,
        role="backup destination",
        action="backup",
        # The source may be the live WAL database, so it is
        # opened read-write: the online backup API then reads a
        # consistent snapshot including uncheckpointed WAL
        # content without stopping the service.
        source_mode="rw",
    )


def restore_database(
    backup: str | Path,
    target: str | Path,
    *,
    force: bool = False,
) -> BackupReport:
    """Restore a verified backup over the target database.

    The backup is verified before the target is touched, and the
    target policies (no overwrite without ``force``, no sidecars
    or write lock even with it) are checked both up front and
    again immediately before the atomic replace.
    """
    resolved_backup = _normalized(backup, role="backup")
    resolved_target = _normalized(target, role="restore target")
    _require_source_file(resolved_backup, role="backup")
    _require_standalone(resolved_backup, role="backup")
    verify_database(resolved_backup)
    _require_destination(
        resolved_target,
        source=resolved_backup,
        force=force,
        role="restore target",
    )
    if force:
        _probe_not_locked(resolved_target, role="restore target")
    return _snapshot_to_destination(
        source=resolved_backup,
        destination=resolved_target,
        force=force,
        role="restore target",
        action="restore",
        # The backup was verified standalone above, so it is
        # opened read-only/immutable and restore never modifies
        # or sprouts sidecars next to the backup file.
        source_mode="ro",
    )


def _default_database_path(env: Mapping[str, str]) -> str:
    configured = env.get("AGENT_DATABASE_PATH")
    if configured is None or configured == "":
        return DEFAULT_DATABASE_PATH
    if not configured.strip():
        raise BackupError(
            "AGENT_DATABASE_PATH is set but blank; set it to the "
            "database file path or unset it"
        )
    return configured


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.persistence",
        description=(
            "Back up, verify, and restore the agent SQLite "
            "database. Backup is safe while the service runs "
            "(online backup API); restore over the service "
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
        else:
            report = restore_database(
                args.backup,
                args.database or _default_database_path(source_env),
                force=args.force,
            )
    except BackupError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report.as_dict(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
