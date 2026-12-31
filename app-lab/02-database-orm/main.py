# 运行：python app-lab/02-database-orm/main.py
"""阶段 2 应用开发 · 02：数据库与 ORM（纯标准库 sqlite3 等价演示）。

本项目没有引入 SQLAlchemy：app/persistence/repository.py 用标准库
sqlite3 + 手写 SQL + Pydantic 记录模型。这里用 dataclass + repository
演示同一套思想，并标注与 SQLAlchemy / Alembic 的对应关系：
- dataclass 记录        ≈ SQLAlchemy 的声明式模型（Mapped[...]）
- Repository 方法       ≈ Session.execute(select(...)) / session.add()
- migrate() 按版本升级  ≈ Alembic migration（upgrade/downgrade）
- with conn: 事务块     ≈ session.begin() / commit / rollback
"""

import sqlite3
from dataclasses import dataclass


@dataclass
class Note:
    id: int | None
    title: str
    body: str
    pinned: bool = False  # v2 迁移新增的列，老数据默认 0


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

    def list_pinned_first(self) -> list[Note]:
        rows = self._conn.execute(
            "SELECT * FROM notes ORDER BY pinned DESC, id"
        ).fetchall()
        return [self._to_note(r) for r in rows]

    @staticmethod
    def _to_note(row: sqlite3.Row) -> Note:
        return Note(row["id"], row["title"], row["body"], bool(row["pinned"]))


def main() -> None:
    conn = sqlite3.connect(":memory:")
    migrate(conn)
    migrate(conn)  # 重复迁移不报错
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
    repo = NoteRepository(conn)
    a = repo.add(Note(None, "普通笔记", "正文"))
    b = repo.add(Note(None, "置顶笔记", "正文", pinned=True))
    assert repo.get(a.id).title == "普通笔记"
    assert repo.get(9999) is None
    assert [n.id for n in repo.list_pinned_first()] == [b.id, a.id]
    # 参数化查询：注入字符串只当普通值，不会删表
    assert conn.execute(
        "SELECT COUNT(*) FROM notes WHERE title = ?", ("x' OR '1'='1",)
    ).fetchone()[0] == 0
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
    print("断言通过：迁移幂等、repository CRUD、参数化、事务回滚")
    print("对照项目：app/persistence/repository.py 的 SQLiteRepository")


if __name__ == "__main__":
    main()
