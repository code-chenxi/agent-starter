# SQL 数据库：用 SQLAlchemy 存会话与消息（清单 阶段1 41-sql-databases） ⭐

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/sql-databases/ 。配套示例：`examples/stage1/41_sql_databases.py`，详细版见 `../详细版/41-sql-databases.md`。

## 一句话理解

Agent 的会话历史、工具调用记录都要落库。这一节用 SQLAlchemy 把**模型（表结构）、会话（连接）、Schema（接口形状）**三件事分清。
官方教程现以 SQLModel 为主线，本材料用已装的 SQLAlchemy 2.0 写法，概念一一对应：表模型、引擎、会话依赖、CRUD 路由。

## 核心要点

- **引擎与会话分工**：`create_engine` 管连接池（全应用一个）；`Session` 是一次工作单元（每请求一个），用完关闭。类比 Java 的 DataSource 与 EntityManager。
- **get_db 是 yield 依赖**：`def get_db(): db = SessionLocal(); try: yield db; finally: db.close()`，33 节的 yield 依赖在这里落地，保证连接回收。
- **表模型与接口 Schema 分开**：ORM 模型（`Mapped[...]`）定义表；Pydantic Schema 定义请求/响应形状。创建用 `XCreate`，返回用带 `id` 的 `XOut`，互不污染。
- **写操作三步**：`db.add(obj)` → `db.commit()` → `db.refresh(obj)` 拿回自增 id。忘了 commit 数据不落库；异常时 `db.rollback()`。
- **查询用 select()**：SQLAlchemy 2.0 风格：`db.scalars(select(Message).where(...).offset(skip).limit(limit)).all()`，分页参数照旧用查询参数校验。
- **关系用 relationship**：会话一对多消息：外键 `ForeignKey` + `relationship(back_populates=...)`，查会话时顺带拿消息，注意 N+1 时用 `selectinload` 预加载。
- **SQLite 起步、结构可迁移**：本地用 SQLite 文件零配置；连接串换成 PostgreSQL 即可迁移大半。表结构变更用 Alembic 迁移，不要靠删库重建。
- **from_attributes 读 ORM 对象**：响应 Schema 设 `model_config = ConfigDict(from_attributes=True)`，FastAPI 才能把 ORM 对象转成响应 JSON。

## 最小例子

```python
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

engine = create_engine("sqlite:///./agent.db", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Base(DeclarativeBase):
    pass

class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(default="")
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation")

class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    role: Mapped[str]
    content: Mapped[str]
    conversation: Mapped[Conversation] = relationship(back_populates="messages")

Base.metadata.create_all(engine)  # 仅起步阶段，正式项目用 Alembic 迁移
```

## 和 agent-starter 的关系

agent-starter 现在无状态，聊完就忘。落库后：每次 `/agent` 调用先建/找会话，用户消息、工具调用、模型回复各存一条 Message，
前端就能拉历史、继续对话；评估时也能回放真实调用记录。这正是 12 周计划里持久化那一周的地基。

## 自测题

1. 为什么每请求一个 Session 而不是全局共用？
2. add 之后为什么还要 commit 和 refresh？
3. 表模型和响应 Schema 为什么分开？

<details><summary>答案</summary>

1. Session 是工作单元且非线程安全，共用会串数据、锁死连接。
2. commit 才落库；refresh 把数据库生成的 id 等字段读回对象。
3. 表结构与接口形状演进节奏不同，且防敏感列被直接暴露。

</details>
