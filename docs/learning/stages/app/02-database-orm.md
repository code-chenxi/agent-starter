# 阶段 2 应用开发 · 02：数据库与 ORM（SQLAlchemy 与迁移）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`app-lab/02-database-orm/main.py`（纯标准库 sqlite3，`python app-lab/02-database-orm/main.py`）。项目落点：`app/persistence/repository.py`、`app/persistence/models.py`。

> 先说清现状：本项目没有引入 SQLAlchemy。持久化用标准库 `sqlite3` + 手写 SQL + Pydantic 记录模型（`SQLiteRepository`），依赖面小、行为完全可控。这一节用 sqlite3 等价演示 ORM 的核心思想，并逐项标注与 SQLAlchemy / Alembic 的对应关系；等项目长到多表关联查询复杂、要换 PostgreSQL 时，再迁移到 SQLAlchemy，概念一一对应、不用重学。

## 本节目标

- 能设计表与外键，用约束而不是应用代码保证数据关系成立；
- 能用 repository 层隔离 SQL，业务代码只见记录对象；
- 理解事务、连接与 Session 的生命周期，知道多步写入为什么必须同事务；
- 理解迁移：schema 变更要版本化、可重复执行、老数据有默认值；
- 知道 ORM 解决什么、不解决什么（N+1、懒加载、方言差异）。

## 这篇学什么

应用状态放内存，重启即丢；放文件自己拼格式，并发与一致性全要自己扛。数据库把持久化、约束、事务、查询交给成熟引擎，应用只负责把业务对象映射成行、把行映射回对象——这层映射就是 ORM（Object-Relational Mapping）。SQLAlchemy 是 Python 生态的事实标准：声明式模型定义表，Session 管理事务与对象状态，`select()` 构造查询；Alembic 管 schema 版本迁移。本节先用 sqlite3 把这些概念的「为什么」弄清，再对照 SQLAlchemy 的「怎么写」。

| 概念 | sqlite3 等价演示（示例/项目） | SQLAlchemy / Alembic 对应 |
|---|---|---|
| 记录模型 | dataclass `Note`；项目 `app/persistence/models.py` 的 Pydantic 记录 | 声明式模型 `class Note(Base): id: Mapped[int] = mapped_column(primary_key=True)` |
| 增删改查 | `NoteRepository.add/get/list_*` 手写 SQL | `session.add()`、`session.get()`、`session.execute(select(Note).where(...))` |
| 事务 | `with conn:` 成功提交、异常回滚 | `with Session.begin():` 或 `session.commit()/rollback()` |
| 连接管理 | 每连接 `PRAGMA foreign_keys=ON`；项目 `_connect()` 统一开 | Engine 连接池 + `sessionmaker`，SQLite 外键需事件监听开启 |
| 迁移 | `migrate()` 按 `PRAGMA user_version` 逐级升级 | Alembic revision 文件 `upgrade()/downgrade()`，`alembic upgrade head` |
| 关系 | 外键列 + JOIN 手写 | `relationship()` + `ForeignKey`，注意懒加载触发的额外查询 |

## 概念讲解

### 表设计：约束写进 schema，不靠自觉

项目三张核心表在 `SQLiteRepository` 初始化时建好：`conversations`、`messages`（外键指会话）、`agent_tasks`（外键指会话），后来又加了审批与幂等声明表。设计要点：主键用文本 id 或自增整数、归属关系用外键表达、状态字段用 CHECK 或应用层状态机约束、时间戳统一 UTC 文本。约束的价值在于兜底：应用代码漏判时，数据库拒绝写入而不是存下坏数据。示例里给不存在的会话插消息会被外键拒绝（阶段 3 第 04 节的示例演示了这一点），这正是约束在干活。

SQLite 的坑：外键是连接级开关，默认关。每条新连接必须执行 `PRAGMA foreign_keys=ON`，项目收进 `_connect()` 就是为了不漏；SQLAlchemy 同理要注册 connect 事件监听。声明了外键却没开开关，等于没声明。

### Repository：SQL 只出现在一层

`SQLiteRepository` 对外的方法全是业务语言：`create_conversation`、`add_message`、`list_messages`、`create_task`、`complete_task`、`claim_approval`……路由与业务层从不拼 SQL。好处有三：表结构变化只改一层；测试可以注入 `:memory:` 或临时文件数据库（`tests/` 里大量用例这样做，绝不指向真实 `data/agent.db`）；安全审查只盯一层——所有查询参数化（`?` 占位符），用户输入永不拼进 SQL 字符串，注入在结构上不可能。

返回值的约定也要统一：「查不到」返回 `None`（上层转 404），「存储打不开」抛 `PersistenceError`（上层转 503）。把不存在当故障、或把故障当不存在，调用方就无法判断该改参数还是该重试。示例的 `get()` 返回 `None` 而不是抛异常，就是这个约定。

### 事务与连接生命周期

多步写入必须同事务：比如「完成任务 + 写助手消息」要么都落库要么都不落，项目有 `complete_task_with_message()` 把两步放进一个事务。`with conn:` 块正常退出提交、抛异常整体回滚；SQLAlchemy 的 `Session.begin()` 同理。反模式是逐步 `commit()`：中途失败留下半成品，数据自相矛盾且难以修复。

连接与 Session 的生命周期要短而明确：一次操作一个事务、物化结果再返回，不要把活游标/未加载的 ORM 对象递给上层——锁释放或连接关闭后再取数会报错或读到不一致数据。SQLAlchemy 的懒加载（lazy loading）是同类问题：对象脱离 Session 后访问未加载的关系属性会抛 `DetachedInstanceError`，或在循环里悄悄触发 N+1 查询（查 100 条会话再逐条查消息 = 101 次查询）。对策是查询时显式 `selectinload/joinedload` 预加载，或在 repository 内把结果物化成记录模型再返回——项目返回 Pydantic 记录而非活行对象，正是这个道理。

### 迁移：schema 变更是版本化工程

表结构会随功能演进：加列、加表、改约束。迁移的纪律是：每步变更有版本号、能重复执行不报错（幂等）、老数据有明确默认值或回填逻辑、升级路径在旧库上测过。示例用 `PRAGMA user_version` 做版本标记，`migrate()` 逐级 `ALTER TABLE ... ADD COLUMN pinned ... DEFAULT 0`；项目里 `_migrate_agent_tasks()`、`_migrate_tool_approvals()` 做同样的事，老审批行按 `created_at + TTL` 回填过期时间。Alembic 把这件事工程化：每次变更生成一个 revision 文件，`upgrade/downgrade` 成对，`alembic upgrade head` 把任意旧库升到最新。无论用哪种，禁止的做法是手工改生产库表结构不留记录——下一个环境就复现不了。

### 顺序与并发的两个细节

消息排序按插入序（自增 id），不用时间戳：同毫秒写入的时间戳会并列，顺序就不稳定。并发写同一行靠原子条件更新：任务终态转换用 `UPDATE ... WHERE status IN ('pending','running')`，只有第一个终态生效，迟到的取消覆盖不了已完成结果（阶段 3 第 04 节细讲）。ORM 不会自动帮你做这两件事，它们是数据建模层面的决定。

## 动手练习

1. 跑示例，确认迁移幂等、事务回滚、参数化防注入三条断言，并把 `migrate()` 改成加一张 `tags` 表的 v3，再跑一遍。
2. 读 `app/persistence/repository.py` 的 `_connect()` 与任意一个 `list_*` 方法，指出外键开关、参数化、物化返回各在哪一行。
3. 用 SQLAlchemy 写法在纸上改写示例的 `NoteRepository`：模型类、`select()` 查询、Session 事务各一段，与手写版对照行数与可读性。
4. 故意把示例的插入改成字符串拼接，构造一个注入输入看它怎样得逞，再改回参数化。

## 常见坑

- 拼接 SQL 字符串：用户输入直接进查询就是注入漏洞，一律参数化。
- 声明外键不开 `PRAGMA foreign_keys=ON`：约束形同虚设，孤儿数据悄悄产生。
- 路由里写 SQL：接口层与表结构耦合，换存储、写测试都痛苦；统一走 repository。
- 逐步 commit 留半成品：多步写入同事务，异常整体回滚。
- 返回活游标/未物化的 ORM 对象：上层取数时连接已关或触发 N+1。
- 手工改表不留迁移记录：环境之间 schema 漂移，问题只在部署时暴露。
- 测试指向真实数据库文件：用 `:memory:` 或临时文件，测试不污染数据。
- 只复制 `.db` 文件备份：WAL 模式最新写入可能还在 `-wal` 文件里；项目有 `app/persistence/backup.py` 的正规备份路径。

## 验收

- [ ] 能说清示例与 SQLAlchemy/Alembic 的逐项对应，并指出项目为何暂不用 ORM；
- [ ] 能为新功能设计表+外键+索引，并写出幂等迁移步骤；
- [ ] repository 方法查不到返回 `None`、存储故障抛明确异常，上层分别转 404/503；
- [ ] 多步写入同事务，能演示中途失败整体回滚；
- [ ] 示例断言全过，且能解释参数化为什么防注入。
