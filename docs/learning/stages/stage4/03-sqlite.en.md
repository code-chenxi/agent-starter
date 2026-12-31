# SQLite and SQL Basics (Checklist: Companion Knowledge 03-sqlite)

## 1. What SQLite is

SQLite is not a database service you install and start; it is a **library embedded in the application**: data lives in a single file, and the application process reads and writes it directly. Mobile apps, browsers, and countless desktop programs use it internally. In Java-world terms: like H2's file mode, but production-grade and a cross-language de facto standard.

Good for: single-machine applications, personal projects, prototypes, modest data volumes and concurrency. Not good for: shared writes across multiple servers or high-concurrency writes — then migrate to PostgreSQL; the SQL syntax is broadly similar, so migration cost is manageable.

## 2. Connecting and creating tables

```python
import sqlite3

conn = sqlite3.connect("app.db")   # creates the file if it does not exist
conn.row_factory = sqlite3.Row     # query results accessible by column name
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
)
""")
conn.commit()
```

The type system is loose: mainly `INTEGER/TEXT/REAL/BLOB`. Primary keys use `INTEGER PRIMARY KEY AUTOINCREMENT` for auto-increment; times are often stored as ISO text, convenient for sorting and comparison.

## 3. CRUD and parameterization

```python
# Insert: ? placeholder
cur.execute("INSERT INTO conversations (title) VALUES (?)", ("第一次对话",))
conn.commit()
new_id = cur.lastrowid

# Query
rows = cur.execute(
    "SELECT id, title, created_at FROM conversations WHERE title LIKE ? ORDER BY id DESC LIMIT ?",
    ("%对话%", 10),
).fetchall()
for row in rows:
    print(row["id"], row["title"])

# Update and delete
cur.execute("UPDATE conversations SET title = ? WHERE id = ?", ("新标题", new_id))
cur.execute("DELETE FROM conversations WHERE id = ?", (new_id,))
conn.commit()
```

**Iron rule: user input always goes through placeholder parameters, never f-string SQL.** String splicing is the entry point for SQL injection: an input like `' OR 1=1 --` can drag out the whole table. Parameterization lets the driver separate data from statement, sealing it off at the root.

Common query clauses: `WHERE` filtering, `ORDER BY` sorting, `LIMIT/OFFSET` pagination, `GROUP BY` grouped aggregation, `JOIN` multi-table association. A pagination endpoint is just the `LIMIT ? OFFSET ?` combination.

## 4. Transactions

When a set of operations needs atomicity, put them in one transaction:

```python
try:
    cur.execute("INSERT INTO messages (conv_id, content) VALUES (?, ?)", (1, "你好"))
    cur.execute("UPDATE conversations SET title = ? WHERE id = ?", ("已更新", 1))
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

Python's sqlite3 implicitly opens a transaction before DML by default; `commit` commits and `rollback` rolls back. Using the `with conn:` context manager auto-commits/rolls back, which is steadier to write.

## 5. Indexes: add them when queries slow down

Once a table grows, querying by some column scans the whole table. Index frequently queried columns:

```sql
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conv_id);
```

Indexes speed up queries but slow down writes and take space. The principle: first measure the slow query, then add an index targeted at it — do not index every column blindly.

## 6. SQLAlchemy: the ORM layer

Hand-written SQL is good for understanding principles; as a project grows, SQLAlchemy maps tables to classes:

```python
from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
```

The SQL databases chapter of the official FastAPI tutorial (tutorial-user guide 41-sql-databases) follows the SQLAlchemy route, managing sessions with yield in dependency injection. Suggested learning order: first understand tables and queries with raw SQL, then adopt the ORM and see what it generates for you.

## 7. Concurrency and connection management

- SQLite allows only one write transaction at a time; reads can be concurrent. Enabling WAL mode improves read/write concurrency: `PRAGMA journal_mode=WAL;`
- In FastAPI, each request uses its own connection/session (the dependency-injection yield pattern); do not share one global connection across threads;
- Close connections when done; leaked connections lock the database.

## 8. Relation to this project

The starter's first persistence step is SQLite: conversations, messages, and task records go into the database, and endpoints upgrade from in-memory dicts to real storage. At deployment, remember: the database file must live in a persistent location (a server disk directory / container volume); putting it in a temp directory loses data on rebuild. Tests use `:memory:` or a tmp_path temporary database to keep cases independent.

## Common pitfalls

- **Splicing SQL with strings**: an injection hole; placeholders are the only correct posture.
- **Forgetting commit**: data was "written" but vanishes on restart, or is rolled back when the connection closes.
- **Sharing a global connection across threads**: sqlite3 forbids it by default, causing errors or corrupted data.
- **Deploying the database file in a temp directory**: container rebuild loses all data.
- **Querying large tables without indexes**: endpoints visibly slow down as data grows.
- **Treating SQLite as a multi-machine shared database**: a database file on a network filesystem corrupts easily.

## Chapter self-check

- [ ] Can independently write table creation, insert, conditional query, and pagination SQL;
- [ ] Can explain how parameterized queries prevent injection;
- [ ] Can use transactions to guarantee atomicity of multi-step operations;
- [ ] Knows what indexes do and when to add them;
- [ ] Can state SQLite's applicability boundaries and when to migrate.
