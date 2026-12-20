import json
import os
import sqlite3
import stat

import pytest

from app.persistence import (
    BackupError,
    SQLiteRepository,
    backup_database,
    restore_database,
    verify_database,
)
from app.persistence.backup import main


def _seeded_database(path, title="backup me"):
    repository = SQLiteRepository(path)
    conversation = repository.create_conversation(title)
    repository.add_message(conversation.id, "user", "hello backup")
    return repository, conversation


def _titles(path):
    repository = SQLiteRepository(path)
    try:
        return [
            conversation.title
            for conversation in repository.list_conversations()
        ]
    finally:
        repository.close()


def test_backup_of_live_wal_database_round_trips(tmp_path):
    database = tmp_path / "agent.db"
    repository, conversation = _seeded_database(database)
    # The repository connection stays open, so the WAL sidecars
    # exist and the newest data may only live in the -wal file;
    # the online backup API must still capture a consistent,
    # standalone snapshot.
    assert (tmp_path / "agent.db-wal").exists()
    destination = tmp_path / "backups" / "agent-backup.db"

    report = backup_database(database, destination)

    assert report.action == "backup"
    assert report.size_bytes == destination.stat().st_size > 0
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600
    # Standalone: no sidecars were created next to the backup,
    # and verifying it does not create any either.
    assert [path.name for path in destination.parent.iterdir()] == [
        "agent-backup.db"
    ]
    verified = verify_database(destination)
    assert verified.action == "verify"
    assert verified.destination is None
    assert [path.name for path in destination.parent.iterdir()] == [
        "agent-backup.db"
    ]
    repository.close()

    restored = tmp_path / "restored" / "agent.db"
    restore_database(destination, restored)
    assert stat.S_IMODE(restored.stat().st_mode) == 0o600
    assert _titles(restored) == ["backup me"]
    reopened = SQLiteRepository(restored)
    try:
        messages = reopened.list_messages(conversation.id)
        assert [message.content for message in messages] == [
            "hello backup"
        ]
    finally:
        reopened.close()


def test_backup_refuses_existing_destination_without_force(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    destination = tmp_path / "backup.db"
    destination.write_bytes(b"previous backup")

    with pytest.raises(BackupError, match="already exists"):
        backup_database(database, destination)
    assert destination.read_bytes() == b"previous backup"

    backup_database(database, destination, force=True)
    assert verify_database(destination).size_bytes > 0
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600


def test_backup_refuses_destination_equal_to_source(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    original = database.read_bytes()

    with pytest.raises(BackupError, match="same file"):
        backup_database(database, database, force=True)
    hard_link = tmp_path / "hard-link.db"
    os.link(database, hard_link)
    with pytest.raises(BackupError, match="same file"):
        backup_database(database, hard_link, force=True)
    assert database.read_bytes() == original


def test_backup_refuses_symlink_destination(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    elsewhere = tmp_path / "elsewhere.db"
    elsewhere.write_bytes(b"do not touch")
    destination = tmp_path / "backup.db"
    destination.symlink_to(elsewhere)

    with pytest.raises(BackupError, match="symlink"):
        backup_database(database, destination, force=True)
    assert elsewhere.read_bytes() == b"do not touch"
    assert destination.is_symlink()


@pytest.mark.parametrize(
    "make_source",
    [
        lambda path: None,  # missing
        lambda path: path.mkdir(),  # directory
        lambda path: path.write_bytes(b"not a database at all"),
        lambda path: path.write_bytes(b""),  # empty file
    ],
)
def test_backup_refuses_unusable_source_and_leaves_nothing(
    tmp_path, make_source
):
    source = tmp_path / "source.db"
    make_source(source)
    destination = tmp_path / "backups" / "backup.db"

    with pytest.raises(BackupError):
        backup_database(source, destination)
    assert not destination.exists()
    # No temporary snapshot is left behind either.
    assert not destination.parent.exists() or (
        list(destination.parent.iterdir()) == []
    )


def test_backup_refuses_memory_source(tmp_path):
    with pytest.raises(BackupError, match=":memory:"):
        backup_database(":memory:", tmp_path / "backup.db")
    assert not (tmp_path / "backup.db").exists()


def test_backup_of_wrong_schema_database_is_refused(tmp_path):
    source = tmp_path / "other.db"
    connection = sqlite3.connect(source)
    connection.execute("CREATE TABLE unrelated (id INTEGER)")
    connection.commit()
    connection.close()
    destination = tmp_path / "backup.db"

    with pytest.raises(BackupError, match="missing required table"):
        backup_database(source, destination)
    assert not destination.exists()
    assert list(tmp_path.glob(".*.tmp")) == []


def test_verify_rejects_corrupt_and_truncated_files(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    intact = backup.read_bytes()

    truncated = tmp_path / "truncated.db"
    truncated.write_bytes(intact[: len(intact) // 2])
    with pytest.raises(BackupError):
        verify_database(truncated)

    corrupted = tmp_path / "corrupted.db"
    damaged = bytearray(intact)
    # Damage page content well past the header; integrity_check
    # must notice rather than blessing the file.
    for offset in range(4096, min(len(damaged), 8192)):
        damaged[offset] ^= 0xFF
    corrupted.write_bytes(bytes(damaged))
    with pytest.raises(BackupError):
        verify_database(corrupted)

    # The intact backup still verifies and is unmodified.
    assert verify_database(backup).size_bytes == len(intact)
    assert backup.read_bytes() == intact


def test_verify_rejects_foreign_key_violations(tmp_path):
    database = tmp_path / "agent.db"
    repository, conversation = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)

    connection = sqlite3.connect(backup)
    connection.execute("PRAGMA foreign_keys=OFF")
    connection.execute(
        "INSERT INTO messages (id, conversation_id, role, content,"
        " created_at) VALUES ('orphan', 'missing', 'user', 'x',"
        " '2026-01-01T00:00:00+00:00')"
    )
    connection.commit()
    connection.close()

    with pytest.raises(BackupError, match="foreign_key_check"):
        verify_database(backup)


def test_restore_refuses_existing_target_without_force(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="current")
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    original = database.read_bytes()

    with pytest.raises(BackupError, match="already exists"):
        restore_database(backup, database)
    assert database.read_bytes() == original


def test_restore_over_cleanly_closed_target_with_force(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="backed up")
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)

    repository, _ = _seeded_database(database, title="later state")
    repository.close()
    assert sorted(_titles(database)) == ["backed up", "later state"]

    report = restore_database(backup, database, force=True)

    assert report.action == "restore"
    assert _titles(database) == ["backed up"]
    assert stat.S_IMODE(database.stat().st_mode) == 0o600
    # The backup file itself is untouched and still standalone.
    assert verify_database(backup).action == "verify"


def test_restore_refuses_live_target_even_with_force(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="live")
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    repository.add_message(
        repository.list_conversations()[0].id, "user", "newer"
    )

    with pytest.raises(BackupError, match="stop the service"):
        restore_database(backup, database, force=True)
    # The live database kept working and lost nothing.
    assert _titles(database) == ["live"]
    repository.close()

    # After a clean close the same restore succeeds.
    restore_database(backup, database, force=True)
    assert _titles(database) == ["live"]


def test_restore_refuses_target_with_stale_sidecars(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    original = database.read_bytes()
    # Simulate a crash that left sidecars behind.
    (tmp_path / "agent.db-wal").write_bytes(b"stale")

    with pytest.raises(BackupError, match="sidecars"):
        restore_database(backup, database, force=True)
    assert database.read_bytes() == original


def test_restore_refuses_corrupt_backup_and_keeps_target(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="current")
    repository.close()
    original = database.read_bytes()
    backup = tmp_path / "backup.db"
    backup.write_bytes(b"SQLite format 3\x00" + b"\x00" * 512)

    with pytest.raises(BackupError):
        restore_database(backup, database, force=True)
    assert database.read_bytes() == original


def test_restore_refuses_backup_with_wal_sidecar(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    # A hand-copied live database: committed content may exist
    # only in the sidecar, so it is not a standalone backup.
    (tmp_path / "backup.db-wal").write_bytes(b"uncheckpointed")
    target = tmp_path / "restored.db"

    with pytest.raises(BackupError, match="not a standalone"):
        restore_database(backup, target)
    with pytest.raises(BackupError, match="not a standalone"):
        verify_database(backup)
    assert not target.exists()


def test_restore_refuses_same_file_and_symlink_target(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    original = backup.read_bytes()

    with pytest.raises(BackupError, match="same file"):
        restore_database(backup, backup, force=True)
    assert backup.read_bytes() == original

    elsewhere = tmp_path / "elsewhere.db"
    elsewhere.write_bytes(b"do not touch")
    target = tmp_path / "target.db"
    target.symlink_to(elsewhere)
    with pytest.raises(BackupError, match="symlink"):
        restore_database(backup, target, force=True)
    assert elsewhere.read_bytes() == b"do not touch"


def test_cli_backup_verify_restore_round_trip(tmp_path, capsys):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="via cli")
    repository.close()
    backup = tmp_path / "cli-backup.db"
    env = {"AGENT_DATABASE_PATH": str(database)}

    assert main(["backup", str(backup)], env=env) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["action"] == "backup"
    assert payload["integrity"] == "ok"
    assert payload["destination"] == str(backup)
    assert "conversations" in payload["tables"]

    assert main(["verify", str(backup)], env=env) == 0
    assert json.loads(capsys.readouterr().out)["action"] == "verify"

    # Restoring over the existing database needs --force.
    assert main(["restore", str(backup)], env=env) == 1
    assert "already exists" in capsys.readouterr().err
    assert main(["restore", str(backup), "--force"], env=env) == 0
    assert json.loads(capsys.readouterr().out)["action"] == "restore"
    assert _titles(database) == ["via cli"]


def test_cli_explicit_database_and_error_exit_codes(tmp_path, capsys):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database)
    repository.close()
    backup = tmp_path / "backup.db"

    assert (
        main(
            ["backup", str(backup), "--database", str(database)],
            env={},
        )
        == 0
    )
    capsys.readouterr()

    missing = tmp_path / "missing.db"
    assert main(["verify", str(missing)], env={}) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "does not exist" in captured.err

    with pytest.raises(SystemExit) as excinfo:
        main(["nonsense"], env={})
    assert excinfo.value.code == 2


def test_cli_blank_database_env_is_an_error(tmp_path, capsys):
    backup = tmp_path / "backup.db"

    assert (
        main(
            ["backup", str(backup)],
            env={"AGENT_DATABASE_PATH": "   "},
        )
        == 1
    )
    assert "AGENT_DATABASE_PATH" in capsys.readouterr().err
    assert not backup.exists()


def test_restore_force_replaces_corrupt_target(tmp_path):
    database = tmp_path / "agent.db"
    repository, _ = _seeded_database(database, title="recover me")
    repository.close()
    backup = tmp_path / "backup.db"
    backup_database(database, backup)
    # The live database is damaged beyond opening; restoring over
    # it is the primary recovery path and must not be refused
    # just because the target no longer parses.
    database.write_bytes(b"SQLite format 3\x00" + b"\xff" * 1024)

    restore_database(backup, database, force=True)

    assert _titles(database) == ["recover me"]
