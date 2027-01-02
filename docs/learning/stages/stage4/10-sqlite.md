# SQLite 与 SQL 基础（清单 配套知识 10-sqlite）

## 1. SQLite 是什么

SQLite 不是一个需要安装启动的数据库服务，而是一个**嵌入应用的库**：数据存在单个文件里，应用进程直接读写。手机 App、浏览器、无数桌面软件内部都用它。类比 Java 世界：类似 H2 的文件模式，但它是生产级、跨语言的事实标准。

适用：单机应用、个人项目、原型、中小数据量与并发。不适用：多台服务器共享写入、高并发写——那时迁 PostgreSQL，SQL 语法大体相通，迁移成本可控。

## 2. 连接与建表

```python
import sqlite3

conn = sqlite3.connect("app.db")   # 文件不存在则创建
conn.row_factory = sqlite3.Row     # 查询结果可按列名访问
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

类型系统宽松：`INTEGER/TEXT/REAL/BLOB` 为主。主键用 `INTEGER PRIMARY KEY AUTOINCREMENT` 自增；时间常用 ISO 文本存储，排序与比较都方便。

## 3. 增删改查与参数化

```python
# 插入：? 占位符
cur.execute("INSERT INTO conversations (title) VALUES (?)", ("第一次对话",))
conn.commit()
new_id = cur.lastrowid

# 查询
rows = cur.execute(
    "SELECT id, title, created_at FROM conversations WHERE title LIKE ? ORDER BY id DESC LIMIT ?",
    ("%对话%", 10),
).fetchall()
for row in rows:
    print(row["id"], row["title"])

# 更新与删除
cur.execute("UPDATE conversations SET title = ? WHERE id = ?", ("新标题", new_id))
cur.execute("DELETE FROM conversations WHERE id = ?", (new_id,))
conn.commit()
```

**铁律：用户输入永远走占位符参数，绝不 f-string 拼 SQL。** 拼接是 SQL 注入的入口：输入 `' OR 1=1 --` 就能把整表拖走。参数化让驱动把数据与语句分离，从根上堵死。

常用查询子句：`WHERE` 过滤、`ORDER BY` 排序、`LIMIT/OFFSET` 分页、`GROUP BY` 分组统计、`JOIN` 多表关联。分页接口就是 `LIMIT ? OFFSET ?` 的组合。

## 4. 事务

一组操作需要原子性时放进同一事务：

```python
try:
    cur.execute("INSERT INTO messages (conv_id, content) VALUES (?, ?)", (1, "你好"))
    cur.execute("UPDATE conversations SET title = ? WHERE id = ?", ("已更新", 1))
    conn.commit()
except Exception:
    conn.rollback()
    raise
```

Python 的 sqlite3 默认在 DML 前隐式开启事务，`commit` 提交、`rollback` 回滚。用 `with conn:` 上下文管理器可以自动提交/回滚，写法更稳。

## 5. 索引：查询变慢时再加

表大了之后，按某列查询会全表扫描。给常查列建索引：

```sql
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conv_id);
```

索引加速查询但拖慢写入、占空间。原则：先测出慢查询，再针对性加索引，不要无脑全列加。

## 6. SQLAlchemy：ORM 层

手写 SQL 适合理解原理；项目变大后用 SQLAlchemy 把表映射成类：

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

FastAPI 官方教程的 SQL 数据库章节（教程-用户指南 41-sql-databases）就是 SQLAlchemy 路线，依赖注入里用 yield 管理 session。理解顺序建议：先裸 SQL 搞懂表与查询，再上 ORM 看它替你生成了什么。

## 7. 并发与连接管理

- SQLite 同一时刻只允许一个写事务，读可并发；开启 WAL 模式可改善读写并发：`PRAGMA journal_mode=WAL;`
- FastAPI 里每个请求用独立连接/session（依赖注入 yield 模式），不要全局共享一个连接跨线程用；
- 连接用完要关，泄漏连接会锁库。

## 8. 与本项目的关系

starter 的持久化第一步就是 SQLite：对话、消息、任务记录落库，接口从内存字典升级为真存储。部署时牢记：库文件要放在持久化位置（服务器磁盘目录/容器 volume），放临时目录会在重建时丢数据。测试用 `:memory:` 或 tmp_path 临时库，保证用例独立。

## 常见坑

- **字符串拼 SQL**：注入漏洞，占位符是唯一正确姿势。
- **忘记 commit**：数据「写了」但重启就没；或连接关闭时被回滚。
- **全局共享连接跨线程**：sqlite3 默认禁止，报错或数据错乱。
- **库文件放临时目录部署**：容器重建数据全丢。
- **无索引大表查询**：数据量上来后接口肉眼变慢。
- **把 SQLite 当多机共享库**：网络文件系统上放库文件极易损坏。

## 本章自检

- [ ] 能独立写建表、插入、条件查询、分页 SQL；
- [ ] 能解释参数化查询防注入的原理；
- [ ] 能用事务保证多步操作原子性；
- [ ] 知道索引的作用与添加时机；
- [ ] 能说清 SQLite 的适用边界与迁移时机。
