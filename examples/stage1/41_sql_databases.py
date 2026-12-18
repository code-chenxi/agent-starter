# 41-sql-databases：SQLAlchemy + SQLite 内存库，会话/消息 CRUD
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import (DeclarativeBase, Mapped, Session, mapped_column,
                            relationship, sessionmaker)
from sqlalchemy.pool import StaticPool

engine = create_engine("sqlite://", connect_args={"check_same_thread": False},
                       poolclass=StaticPool)  # 内存库共用同一连接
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


Base.metadata.create_all(engine)
app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ConversationCreate(BaseModel):
    title: str = ""


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str


class MessageCreate(BaseModel):
    role: str
    content: str


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: int
    role: str
    content: str


@app.post("/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(payload: ConversationCreate,
                        db: Annotated[Session, Depends(get_db)]):
    conv = Conversation(**payload.model_dump())
    db.add(conv); db.commit(); db.refresh(conv)
    return conv


@app.post("/conversations/{cid}/messages", response_model=MessageOut, status_code=201)
def create_message(cid: int, payload: MessageCreate,
                   db: Annotated[Session, Depends(get_db)]):
    if db.get(Conversation, cid) is None:
        raise HTTPException(404, "会话不存在")
    msg = Message(conversation_id=cid, **payload.model_dump())
    db.add(msg); db.commit(); db.refresh(msg)
    return msg


@app.get("/conversations/{cid}/messages", response_model=list[MessageOut])
def list_messages(cid: int, db: Annotated[Session, Depends(get_db)],
                  skip: int = 0, limit: int = 50):
    stmt = (select(Message).where(Message.conversation_id == cid)
            .order_by(Message.id).offset(skip).limit(limit))
    return db.scalars(stmt).all()


if __name__ == "__main__":
    client = TestClient(app)
    cid = client.post("/conversations", json={"title": "第一次对话"}).json()["id"]
    for role, text in [("user", "calc 12*8+5"), ("assistant", "101")]:
        r = client.post(f"/conversations/{cid}/messages",
                        json={"role": role, "content": text})
        assert r.status_code == 201, r.text
    msgs = client.get(f"/conversations/{cid}/messages").json()
    assert [m["content"] for m in msgs] == ["calc 12*8+5", "101"]
    assert client.post("/conversations/999/messages",
                       json={"role": "user", "content": "x"}).status_code == 404
    print("41 OK：建会话/加消息/查列表/404 全部通过（SQLite 内存库）")
