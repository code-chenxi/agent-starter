# 02 数据库与 ORM（SQLAlchemy 与迁移）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套参考：`app-lab/02-database-orm/main.py`（纯标准库 sqlite3，`python app-lab/02-database-orm/main.py`）。动手对象：`app/persistence/repository.py`、`app/persistence/models.py`。

> 本篇是任务单，不讲概念：SQL 数据库与 ORM 已在阶段 1 学完（回链见下）。项目现状是没有引入 SQLAlchemy，用标准库 `sqlite3` + 手写 SQL + Pydantic 记录模型（`SQLiteRepository`）；本篇就在这套实现上给自己的项目加一张新表，走完建表、迁移、repository、接口、测试全链路。等关联查询复杂到要换 PostgreSQL 时再迁 SQLAlchemy，概念与阶段 1 原文一一对应。

## 目标

- 给 `app/` 新增一张带外键的表，约束写进 schema 而不是靠应用代码自觉；
- 新表的 SQL 只出现在 repository 层，业务与路由只见记录对象；
- schema 变更走幂等迁移：老库升级不丢数据、重复执行不报错；
- 多步写入同事务，中途失败整体回滚，并有测试证明。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行（示例需求：给会话加标签；也可以换成你真正需要的表，步骤不变）：

1. **跑参考示例**：`python app-lab/02-database-orm/main.py`，确认迁移幂等、事务回滚、参数化防注入三条断言都过。
2. **设计表**：写下新表（如 `conversation_tags`）的 schema：主键、外键指向 `conversations(id)` 并声明 `ON DELETE CASCADE`、必要的 `CHECK`/`UNIQUE` 约束、按查询方式建索引；先想清「删会话时标签怎么办」「同一标签能否重复贴」再落 SQL。
3. **写迁移**：在 `SQLiteRepository` 的迁移路径里加这一步（参照现有的 `_migrate_*` 方法）：新库直接建表、老库逐级升级、重复启动不报错、老数据有明确默认值；用一个旧版本数据库文件实测升级一次。
4. **加 repository 方法**：在 `app/persistence/repository.py` 加增删查方法（如 `add_tag` / `list_tags` / `remove_tag`），全部参数化查询（`?` 占位符），查不到返回 `None`、存储故障抛 `PersistenceError`，返回物化后的记录对象，不把活游标递给上层；确认新连接的外键开关在 `_connect()` 里统一开启。
5. **接接口**：在 `app/api/` 加对应路由（如 `POST/GET/DELETE /conversations/{id}/tags`），路由只做 HTTP 翻译：会话不存在转 404、约束冲突转明确错误码，不在路由里拼 SQL。
6. **补测试**：在 `tests/` 加用例，数据库用 `:memory:` 或临时文件（绝不指向真实 `data/agent.db`）：正常增删查、给不存在的会话加标签被外键拒绝、删会话后标签级联消失、多步写入中途失败整体回滚（参照代码示例的事务回滚写法）。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [SQL 数据库：用 SQLAlchemy 存会话与消息](../stage1/41-sql-databases.md)——表模型、Session、依赖里管连接生命周期的框架接法；本篇手写 SQL 的每一步都能在原文找到对应物。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

项目代码 `app/persistence/repository.py` 节选：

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

配套示例 `app-lab/02-database-orm/main.py` 节选：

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

配套示例 `app-lab/02-database-orm/main.py` 节选：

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

配套示例 `app-lab/02-database-orm/main.py` 节选：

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

## 验收标准

- [ ] 新表上线：schema 含外键、约束与索引，能说清每条约束防什么坏数据；
- [ ] 迁移幂等：老库升级数据不丢，重复启动/重复执行迁移不报错；
- [ ] SQL 只在 repository 层，全部参数化；路由与业务层 grep 不到新表的 SQL；
- [ ] 查不到返回 `None` 转 404、存储故障抛明确异常转 503，两条路径都有测试；
- [ ] 多步写入同事务，有中途失败整体回滚的测试；
- [ ] 新增测试全绿且只用内存/临时数据库；参考示例断言全过。

## 进阶任务

- 数据库迁移：用 Alembic（或手写迁移脚本）给现有表加一列、加一个索引，写清升级与回滚。
- 给高频查询加索引，用 `EXPLAIN` 对比加前加后的查询计划。
- 事务练习：一个操作写两张表，中途抛错时两张表都不落数据，并写测试验证回滚。

验收：迁移能升能降、数据不丢；回滚测试通过；能说清索引加在哪、为什么。

## 常见坑

- 拼接 SQL 字符串：用户输入直接进查询就是注入漏洞，一律参数化。
- 声明外键不开 `PRAGMA foreign_keys=ON`：约束形同虚设，孤儿数据悄悄产生。
- 路由里写 SQL：接口层与表结构耦合，换存储、写测试都痛苦；统一走 repository。
- 逐步 commit 留半成品：多步写入同事务，异常整体回滚。
- 返回活游标/未物化的 ORM 对象：上层取数时连接已关或触发 N+1。
- 手工改表不留迁移记录：环境之间 schema 漂移，问题只在部署时暴露。
- 测试指向真实数据库文件：用 `:memory:` 或临时文件，测试不污染数据。
- 只复制 `.db` 文件备份：WAL 模式最新写入可能还在 `-wal` 文件里；项目有 `app/persistence/backup.py` 的正规备份路径。
