# 02 Database and ORM (SQLAlchemy and Migrations)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/02-database-orm/main.py` (pure standard library sqlite3, `python app-lab/02-database-orm/main.py`). Hands-on targets: `app/persistence/repository.py`, `app/persistence/models.py`.

> This article is a task sheet, not a concept lesson: SQL databases and ORM were already covered in Stage 1 (see links back below). The project's current state is that SQLAlchemy has not been introduced; it uses the standard library `sqlite3` + hand-written SQL + Pydantic record models (`SQLiteRepository`); this article adds a new table to your own project on top of this implementation, walking the full chain of table creation, migration, repository, API, and tests. When relational queries get complex enough to switch to PostgreSQL, migrate to SQLAlchemy then; the concepts map one-to-one onto the Stage 1 original text.

## Goals

- Add a new table with a foreign key to `app/`, with constraints written into the schema rather than relying on application code to behave;
- The new table's SQL appears only in the repository layer; business logic and routes only see record objects;
- Schema changes go through idempotent migrations: upgrading an old database loses no data, and running it repeatedly does not error;
- Multi-step writes happen in the same transaction, a failure midway rolls everything back, and a test proves it.

## Hands-on Tasks

Do these on your own project in `app/`, in order (example requirement: add tags to conversations; you can also switch to a table you actually need — the steps stay the same):

1. **Run the reference example**: `python app-lab/02-database-orm/main.py`, confirm the three assertions — idempotent migration, transaction rollback, and parameterization preventing injection — all pass.
2. **Design the table**: Write down the schema of the new table (for example `conversation_tags`): primary key, a foreign key pointing to `conversations(id)` declaring `ON DELETE CASCADE`, necessary `CHECK`/`UNIQUE` constraints, and indexes built according to the query patterns; first think through "what happens to tags when a conversation is deleted" and "can the same tag be applied repeatedly" before writing the SQL.
3. **Write the migration**: Add this step to the migration path in `SQLiteRepository` (refer to the existing `_migrate_*` methods): a new database creates the table directly, an old database upgrades step by step, repeated startups do not error, and old data has a clear default value; test the upgrade once with an old-version database file.
4. **Add repository methods**: In `app/persistence/repository.py`, add create/delete/query methods (for example `add_tag` / `list_tags` / `remove_tag`), all with parameterized queries (`?` placeholders); not found returns `None`, a storage failure throws `PersistenceError`, and what is returned is a materialized record object — do not hand a live cursor to the upper layer; confirm the foreign key switch for new connections is enabled uniformly in `_connect()`.
5. **Wire up the API**: In `app/api/`, add the corresponding routes (for example `POST/GET/DELETE /conversations/{id}/tags`); routes only do HTTP translation: a nonexistent conversation becomes a 404, a constraint conflict becomes a clear error code, and no SQL is assembled in routes.
6. **Add tests**: In `tests/`, add test cases, with the database using `:memory:` or a temporary file (never pointing at the real `data/agent.db`): normal create/delete/query, adding a tag to a nonexistent conversation is rejected by the foreign key, after deleting a conversation its tags disappear by cascade, and a multi-step write failing midway rolls everything back (refer to the transaction rollback pattern in the code example).

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [SQL Databases: Storing Conversations and Messages with SQLAlchemy](../stage1/41-sql-databases.en.md) — the framework wiring for table models, Session, and managing the connection lifecycle in dependencies; every step of the hand-written SQL in this article has a counterpart in the original text.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the project code `app/persistence/repository.py`:

```python
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('system', 'user', 'assistant', 'tool')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, created_at);
```

Excerpt from the companion example `app-lab/02-database-orm/main.py`:

```python
class NoteRepository:
    """SQL 只出现在这里；路由/业务层只见 Note 对象。"""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")  # 连接级开关

    def add(self, note: Note) -> Note:
        with self._conn:  # 事务：成功提交、异常整体回滚
            cur = self._conn.execute(
                "INSERT INTO notes (title, body, pinned) VALUES (?, ?, ?)",
                (note.title, note.body, int(note.pinned)),
            )
        note.id = cur.lastrowid
        return note

    def get(self, note_id: int) -> Note | None:
        row = self._conn.execute(
            "SELECT * FROM notes WHERE id = ?", (note_id,)
        ).fetchone()
        return self._to_note(row) if row else None  # 查不到是 None，不是异常
```

Excerpt from the companion example `app-lab/02-database-orm/main.py`:

```python
# 事务回滚：第二条违反 NOT NULL，第一条也不落库
before = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
try:
    with conn:
        conn.execute(
            "INSERT INTO notes (title, body) VALUES ('t', 'b')")
        conn.execute(
            "INSERT INTO notes (title, body) VALUES (NULL, 'b')")
except sqlite3.IntegrityError:
    pass
assert conn.execute(
    "SELECT COUNT(*) FROM notes").fetchone()[0] == before
```

Excerpt from the companion example `app-lab/02-database-orm/main.py`:

```python
def migrate(conn: sqlite3.Connection) -> None:
    """按 PRAGMA user_version 逐级升级，可重复执行（幂等）。"""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version < 1:
        conn.execute(
            "CREATE TABLE notes (id INTEGER PRIMARY KEY,"
            " title TEXT NOT NULL, body TEXT NOT NULL)"
        )
        conn.execute("PRAGMA user_version = 1")
        version = 1
    if version < 2:  # Alembic 里这一步是一个 revision 文件
        conn.execute(
            "ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0"
        )
        conn.execute("PRAGMA user_version = 2")
    conn.commit()
```

## Acceptance Criteria

- [ ] The new table is live: the schema contains foreign keys, constraints, and indexes, and you can explain what bad data each constraint prevents;
- [ ] Migrations are idempotent: upgrading an old database loses no data, and repeated startups / repeated migration runs do not error;
- [ ] SQL is only in the repository layer, all parameterized; grepping routes and the business layer finds no SQL for the new table;
- [ ] Not found returns `None` becoming a 404, and a storage failure throws a clear exception becoming a 503; both paths have tests;
- [ ] Multi-step writes are in the same transaction, with a test for a midway failure rolling everything back;
- [ ] The new tests are all green and use only in-memory / temporary databases; all assertions in the reference example pass.

## Advanced Tasks

- Database migration: use Alembic (or a hand-written migration script) to add a column and an index to an existing table, writing out the upgrade and the rollback clearly.
- Add an index for a high-frequency query, and use `EXPLAIN` to compare the query plan before and after adding it.
- Transaction exercise: one operation writes two tables; when it throws midway, neither table persists data, and write a test verifying the rollback.

Acceptance: the migration can go up and down with no data loss; the rollback test passes; you can explain where the index was added and why.

## Common Pitfalls

- Concatenating SQL strings: user input going directly into a query is an injection vulnerability; always parameterize.
- Declaring a foreign key without enabling `PRAGMA foreign_keys=ON`: the constraint is a dead letter, and orphan data quietly appears.
- Writing SQL in routes: the API layer couples to the table structure, making both switching storage and writing tests painful; always go through the repository.
- Committing step by step, leaving half-finished work: multi-step writes go in the same transaction, and an exception rolls everything back.
- Returning a live cursor / unmaterialized ORM object: by the time the upper layer fetches data, the connection is closed or an N+1 is triggered.
- Manually altering tables without leaving a migration record: schemas drift between environments, and problems only surface at deployment time.
- Tests pointing at a real database file: use `:memory:` or a temporary file, so tests do not pollute data.
- Backing up by only copying the `.db` file: in WAL mode, the latest writes may still be in the `-wal` file; the project has a proper backup path in `app/persistence/backup.py`.
