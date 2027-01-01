# 运行：python app-lab/07-alembic-migrations/main.py
"""阶段 2 应用开发 · 07：数据库迁移 Alembic（纯标准库 sqlite3 等价演示）。

真实项目引入 SQLAlchemy 后，迁移由 Alembic 管理；本项目当前是
sqlite3 + 手写迁移（见 02 篇）。这里用等价结构演示同一套思想：
- Migration(revision, down_revision) ≈ Alembic 的一个 revision 文件
- alembic_version 表                ≈ Alembic 记录当前版本的那张表
- upgrade("head") / downgrade(-1)   ≈ alembic upgrade head / downgrade -1
- 链校验（单头、无环、父存在）       ≈ alembic heads / history 的检查
- schema_diff()                     ≈ alembic revision --autogenerate 的比对
对应 Java 世界：Flyway 的 V1__init.sql / V2__add_pinned.sql 版本脚本，
只是 Alembic 的每个 revision 同时写 upgrade 与 downgrade 两方向。
"""

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class Migration:
    revision: str                      # 本次迁移的唯一 id，如 "0002"
    down_revision: str | None          # 父版本；第一个迁移为 None
    upgrade: Callable[[sqlite3.Connection], None]
    downgrade: Callable[[sqlite3.Connection], None]
    description: str = ""


class MigrationError(Exception):
    pass


def validate_chain(migrations: list[Migration]) -> list[Migration]:
    """校验迁移链：revision 不重复、父版本存在、只有一个 head、无环。

    返回从根到 head 的有序列表。两个人各写一个迁移挂在同一父版本上
    就会出现两个 head（分叉），必须先 merge 才能 upgrade——这正是
    Alembic 报 "Multiple head revisions are present" 的场景。
    """
    by_rev = {m.revision: m for m in migrations}
    if len(by_rev) != len(migrations):
        raise MigrationError("revision 重复")
    children: dict[str | None, list[str]] = {}
    for m in migrations:
        if m.down_revision is not None and m.down_revision not in by_rev:
            raise MigrationError(f"{m.revision} 的父版本 {m.down_revision} 不存在")
        children.setdefault(m.down_revision, []).append(m.revision)
    heads = [r for r in by_rev if r not in children]
    if len(heads) != 1:
        raise MigrationError(f"迁移链分叉，head 有 {len(heads)} 个：{heads}")
    ordered, seen, cur = [], set(), heads[0]
    while cur is not None:             # 沿 down_revision 回溯到根
        if cur in seen:
            raise MigrationError("迁移链有环")
        seen.add(cur)
        ordered.append(by_rev[cur])
        cur = by_rev[cur].down_revision
    if len(ordered) != len(migrations):
        raise MigrationError("存在游离迁移（不在主链上）")
    return list(reversed(ordered))


class Migrator:
    """驱动 upgrade/downgrade，并把当前版本写进 alembic_version 表。"""

    def __init__(self, conn: sqlite3.Connection, migrations: list[Migration]):
        self._conn = conn
        self._ordered = validate_chain(migrations)
        conn.execute(
            "CREATE TABLE IF NOT EXISTS alembic_version "
            "(version_num TEXT NOT NULL)"
        )
        conn.commit()

    def current(self) -> str | None:
        row = self._conn.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()
        return row[0] if row else None

    def _set_current(self, revision: str | None) -> None:
        self._conn.execute("DELETE FROM alembic_version")
        if revision is not None:
            self._conn.execute(
                "INSERT INTO alembic_version VALUES (?)", (revision,)
            )

    def upgrade(self, target: str = "head") -> None:
        """逐级向前执行 upgrade；每一步与版本记录同事务，失败整体回滚。"""
        revisions = [m.revision for m in self._ordered]
        stop = len(revisions) if target == "head" else revisions.index(target) + 1
        start = revisions.index(self.current()) + 1 if self.current() else 0
        for m in self._ordered[start:stop]:
            with self._conn:           # DDL + 改版本号，一个事务
                m.upgrade(self._conn)
                self._set_current(m.revision)

    def downgrade(self, steps: int = 1) -> None:
        """向后回退 steps 步，执行每一步的 downgrade。"""
        revisions = [m.revision for m in self._ordered]
        idx = revisions.index(self.current()) if self.current() else -1
        for _ in range(steps):
            if idx < 0:
                raise MigrationError("已在最旧版本，无法继续 downgrade")
            m = self._ordered[idx]
            with self._conn:
                m.downgrade(self._conn)
                self._set_current(m.down_revision)
            idx -= 1


def schema_diff(conn: sqlite3.Connection, table: str,
                model_columns: set[str]) -> dict[str, set[str]]:
    """autogenerate 的核心：模型声明的列 vs 数据库实际的列，求差集。

    Alembic 比对的是 SQLAlchemy metadata 与反射出的真实 schema，
    生成 add_column / drop_column 草稿；草稿必须人工审——改名会被
    看成「删旧列 + 加新列」，直接执行就丢数据。
    """
    actual = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    return {"add": model_columns - actual, "drop": actual - model_columns}


def build_migrations() -> list[Migration]:
    return [
        Migration(
            "0001", None,
            upgrade=lambda c: c.execute(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY,"
                " title TEXT NOT NULL, body TEXT NOT NULL)"),
            downgrade=lambda c: c.execute("DROP TABLE notes"),
            description="建 notes 表",
        ),
        Migration(
            "0002", "0001",
            upgrade=lambda c: c.execute(
                "ALTER TABLE notes ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0"),
            # sqlite 旧版不支持 DROP COLUMN 时要重建表；这里直接用新语法
            downgrade=lambda c: c.execute(
                "ALTER TABLE notes DROP COLUMN pinned"),
            description="notes 加 pinned 列（老数据默认 0）",
        ),
        Migration(
            "0003", "0002",
            upgrade=lambda c: c.execute(
                "CREATE INDEX idx_notes_pinned ON notes(pinned, id)"),
            downgrade=lambda c: c.execute("DROP INDEX idx_notes_pinned"),
            description="给置顶查询加索引",
        ),
    ]


def main() -> None:
    conn = sqlite3.connect(":memory:")
    migrator = Migrator(conn, build_migrations())
    assert migrator.current() is None

    # 只升到 0001，写入老数据，再升到 head：数据不丢、新列有默认值
    migrator.upgrade("0001")
    conn.execute("INSERT INTO notes (title, body) VALUES ('旧笔记', '正文')")
    conn.commit()
    migrator.upgrade("head")
    assert migrator.current() == "0003"
    row = conn.execute("SELECT title, pinned FROM notes").fetchone()
    assert row == ("旧笔记", 0)
    migrator.upgrade("head")           # 已在 head，重复执行是空操作（幂等）

    # autogenerate 式比对：模型多声明一列 archived，差集应只报 add
    diff = schema_diff(conn, "notes", {"id", "title", "body", "pinned", "archived"})
    assert diff == {"add": {"archived"}, "drop": set()}

    # downgrade 两步回到 0001：索引与 pinned 列消失，数据还在
    migrator.downgrade(2)
    assert migrator.current() == "0001"
    cols = {r[1] for r in conn.execute("PRAGMA table_info(notes)")}
    assert cols == {"id", "title", "body"}
    assert conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0] == 1
    migrator.upgrade("head")           # 再升回去，链可往返
    assert migrator.current() == "0003"

    # 分叉检测：两个迁移挂同一父版本 → 两个 head → 拒绝
    forked = build_migrations() + [Migration(
        "0003b", "0002", lambda c: None, lambda c: None, "同事并行写的迁移")]
    try:
        validate_chain(forked)
        raise AssertionError("分叉链应被拒绝")
    except MigrationError:
        pass

    print("断言通过：版本链校验、upgrade/downgrade 往返、老数据不丢、"
          "分叉检测、schema 差集")
    print("对照项目：app/persistence/repository.py 的手写 _migrate_*；"
          "换 SQLAlchemy 后由 Alembic 接管")


if __name__ == "__main__":
    main()
