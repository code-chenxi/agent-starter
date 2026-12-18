# SQL 数据库：用 SQLAlchemy 存会话与消息（清单 阶段1 41-sql-databases） ⭐

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/sql-databases/ 。配套示例：`examples/stage1/41_sql_databases.py`，提炼版见 `../提炼版/41-sql-databases.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

Agent 的会话历史、工具调用记录都要落库。这一节用 SQLAlchemy 把**模型（表结构）、会话（连接）、Schema（接口形状）**三件事分清。
官方教程现以 SQLModel 为主线，本材料用已装的 SQLAlchemy 2.0 写法，概念一一对应：表模型、引擎、会话依赖、CRUD 路由。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

## 三件套：引擎、会话工厂、get_db

```python
engine = create_engine("sqlite:///./agent.db",
                       connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

`check_same_thread=False` 是 SQLite 在多线程（FastAPI 线程池跑同步路由）下的必要参数，换 PostgreSQL 就不需要。路由里 `db: Annotated[Session, Depends(get_db)]` 拿到会话，请求结束依赖的 finally 自动关闭。注意：同步 SQLAlchemy 配同步路由（`def`）没问题；若路由是 `async def` 却用同步会话，会阻塞事件循环——要么全同步，要么上异步引擎（`create_async_engine`），别混。

## 表模型：Mapped 注解写法

SQLAlchemy 2.0 用 `Mapped[类型]` + `mapped_column` 声明列，类型标注同时给编辑器和 ORM 用，和 Pydantic 的体验接近。主键、外键、默认值、索引都在列上声明。`Base.metadata.create_all(engine)` 按模型建表，适合起步和测试；表结构一旦要演进（加列、改类型），正式做法是 Alembic 生成迁移脚本，`create_all` 不会修改已存在的表。

## Schema 分层：Create 与 Out

```python
class MessageCreate(BaseModel):
    role: str
    content: str

class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: int
    role: str
    content: str
```

创建时客户端不该传 `id`（数据库生成），返回时必须带 `id`。两个 Schema 把这件事写死在类型里。`from_attributes=True` 允许 Pydantic 从 ORM 对象的属性读值，否则它只认字典，响应会 500。这和 36 节 User/UserInDB 分开是同一个思想：**存储形状 ≠ 接口形状**。

## CRUD 路由的固定套路

```python
@app.post("/conversations/{cid}/messages", response_model=MessageOut, status_code=201)
def create_message(cid: int, payload: MessageCreate,
                   db: Annotated[Session, Depends(get_db)]):
    conv = db.get(Conversation, cid)
    if conv is None:
        raise HTTPException(404, "会话不存在")
    msg = Message(conversation_id=cid, **payload.model_dump())
    db.add(msg); db.commit(); db.refresh(msg)
    return msg
```

套路：先查父资源不存在 404；构造 ORM 对象；add/commit/refresh；返回对象由 response_model 转 JSON。列表接口加 `skip/limit` 分页并给 limit 上限，防止一次拉全表。

## 关系与 N+1

`relationship` 让 `conversation.messages` 直接拿到消息列表，ORM 在背后发查询。坑在列表场景：查 100 个会话再逐个访问 `.messages`，会多发 100 条 SQL（N+1）。解法是查询时预加载：`select(Conversation).options(selectinload(Conversation.messages))`，两条 SQL 搞定。先记住症状——接口随数据量线性变慢且日志里 SQL 刷屏——再对症下药。

## 事务与异常

一个请求内的多次写操作应在一个事务里：全部成功才 commit，中途异常 rollback，避免半成品数据。Session 默认开启事务，commit 即提交。唯一约束冲突等 `IntegrityError` 要捕获转成 409 之类的语义化响应，别让 500 裸奔到前端。批量导入等长事务要拆小，别长时间占连接。

## 示例验证点

配套示例用 SQLite 内存库（StaticPool 保证同一连接）建会话与消息表，验证：建会话 201、往会话加两条消息、按会话查消息列表分页、给不存在的会话加消息 404。内存库跑完即弃，不污染项目目录，测试里也推荐这套（49 节）。

## 常见坑

- 全局共用一个 Session，多请求串数据且连接不回收。
- 忘了 commit，接口返回成功但重启后数据没了。
- 响应 Schema 漏 `from_attributes=True`，返回 ORM 对象时 500。
- `async def` 路由里用同步 Session，阻塞事件循环。
- 靠 `create_all` 改表结构，已存在的表不会被更新，正式项目用 Alembic。

## 落到 agent-starter

agent-starter 落库设计（可直接照此建表）：`conversations(id, username, title, created_at)`、`messages(id, conversation_id, role, content, created_at)`、
`tool_calls(id, message_id, tool, args_json, result_json)`。`/agent` 流程变为：验 JWT 拿用户（38 节）→ 建/取会话 → 存用户消息 → 调模型与工具 → 存回复与工具调用 → 返回。username 列让每人只能查自己的会话；created_at 给历史排序和评估回放用。SQLite 文件放项目目录起步，部署时连接串切 PostgreSQL，模型代码不动。

## 本章自检

1. get_db 为什么用 yield 依赖？
2. N+1 是什么、怎么解？
3. 同步 Session 能放进 async 路由吗？

<details><summary>答案</summary>

1. 请求结束时 finally 关闭会话，回收连接，异常路径也不漏。
2. 列表逐项触发子查询；用 selectinload 预加载。
3. 不能，会阻塞事件循环；同步路由配同步会话，或换异步引擎。

</details>
