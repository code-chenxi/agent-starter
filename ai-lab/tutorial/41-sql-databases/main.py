# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/41-sql-databases/main.py
"""阶段 1 第 41 节：SQL 数据库 CRUD。

ai-lab 没有安装 SQLModel，这里用标准库 sqlite3 + Pydantic 模型
实现同样的结构：表模型/数据模型分离、会话依赖、commit/refresh 语义。
真实项目可换回 SQLModel/SQLAlchemy，路由形状基本不变。
"""

import sqlite3
import threading
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# 文档里 engine 指向 sqlite:///database.db 文件；
# 这里用内存库方便练习、重启即清空，连接只建一份全程复用。
sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"  # 仅作对照说明，未真正使用
connect_args = {"check_same_thread": False}  # 允许跨线程用同一连接
connection = sqlite3.connect(":memory:", **connect_args)
connection.row_factory = sqlite3.Row  # 查询结果可按列名取值
_lock = threading.RLock()  # 共享连接时用锁串行化写操作，避免并发踩踏

# 给会话类型起个别名，对应文档里的 Session。
Session = sqlite3.Connection


# ---------- 单模型版：一个模型既当表又当出入参（/single 前缀） ----------

class HeroSingle(BaseModel):
    """单模型写法：id 可由客户端传、secret_name 也会原样返回，仅作对照。"""

    id: int | None = Field(default=None)  # 主键，留空则由数据库生成
    name: str  # 建了索引的列，按名字查更快
    age: int | None = Field(default=None)  # 同样建索引
    secret_name: str


# ---------- 多模型版：按用途拆分（/heroes 主线） ----------

class HeroBase(BaseModel):
    """各模型共享的公开字段。"""

    name: str
    age: int | None = None


class Hero(HeroBase):
    """表模型对应的完整记录：多了主键和不对外公开的秘密名字。"""

    id: int | None = None
    secret_name: str


class HeroPublic(HeroBase):
    """返回给客户端的形状：id 必有，且不含 secret_name。"""

    id: int


class HeroCreate(HeroBase):
    """创建时客户端能传的字段：不许自己指定 id。"""

    secret_name: str


class HeroUpdate(HeroBase):
    """更新时所有字段都可选，只传想改的那些。"""

    name: str | None = None
    age: int | None = None
    secret_name: str | None = None


def create_db_and_tables() -> None:
    """建表与索引；重复调用无副作用，相当于 metadata.create_all。"""
    with _lock:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS hero_single (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER,
                secret_name TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_hero_single_name ON hero_single(name);
            CREATE INDEX IF NOT EXISTS ix_hero_single_age ON hero_single(age);
            CREATE TABLE IF NOT EXISTS hero (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER,
                secret_name TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS ix_hero_name ON hero(name);
            CREATE INDEX IF NOT EXISTS ix_hero_age ON hero(age);
            """
        )
        connection.commit()


def get_session():
    """会话依赖：每个请求拿到连接，用完自动释放（共享连接不真正关闭）。"""
    with _lock:
        yield connection


# 把“连接 + 依赖”打包成一个可复用的注解类型。
SessionDep = Annotated[Session, Depends(get_session)]

# 启动时建表：scope="lifespan" 表示这个依赖在应用生命周期内只跑一次。
app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])
create_db_and_tables()  # 导入时先建好，方便不走 lifespan 直接调用


def _row_to_hero(row: sqlite3.Row) -> Hero:
    """把一行查询结果组装回表模型，相当于 ORM 的对象映射。"""
    return Hero(
        id=row["id"], name=row["name"], age=row["age"], secret_name=row["secret_name"]
    )


# ---------- 单模型版路由 ----------

@app.post("/single/heroes/")
def create_hero_single(hero: HeroSingle, session: SessionDep) -> HeroSingle:
    """单模型创建：能传 id、会回显 secret_name，这正是多模型要修的问题。"""
    try:
        cursor = session.execute(
            "INSERT INTO hero_single (id, name, age, secret_name) VALUES (?, ?, ?, ?)",
            (hero.id, hero.name, hero.age, hero.secret_name),
        )
        session.commit()  # 写操作必须提交才落库
    except sqlite3.IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Hero id already exists") from None
    hero.id = cursor.lastrowid  # 相当于 refresh：拿回数据库生成的主键
    return hero


@app.get("/single/heroes/")
def read_heroes_single(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,  # limit 上限 100，防一次拉爆
) -> list[HeroSingle]:
    """单模型列表：offset/limit 分页。"""
    rows = session.execute(
        "SELECT * FROM hero_single ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    return [HeroSingle(**dict(row)) for row in rows]


@app.get("/single/heroes/{hero_id}")
def read_hero_single(hero_id: int, session: SessionDep) -> HeroSingle:
    """单模型查单个，查不到给 404。"""
    row = session.execute(
        "SELECT * FROM hero_single WHERE id = ?", (hero_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Hero not found")
    return HeroSingle(**dict(row))


@app.delete("/single/heroes/{hero_id}")
def delete_hero_single(hero_id: int, session: SessionDep):
    """单模型删除：先确认存在，再删并提交。"""
    row = session.execute(
        "SELECT id FROM hero_single WHERE id = ?", (hero_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Hero not found")
    session.execute("DELETE FROM hero_single WHERE id = ?", (hero_id,))
    session.commit()
    return {"ok": True}


# ---------- 多模型版路由（主线） ----------

@app.post("/heroes/", response_model=HeroPublic)
def create_hero(hero: HeroCreate, session: SessionDep):
    """用 HeroCreate 收、HeroPublic 回：id 由库生成，秘密字段不外泄。"""
    db_hero = Hero.model_validate(hero)  # 入参模型转表模型，相当于 model_validate
    cursor = session.execute(
        "INSERT INTO hero (name, age, secret_name) VALUES (?, ?, ?)",
        (db_hero.name, db_hero.age, db_hero.secret_name),
    )
    session.commit()
    db_hero.id = cursor.lastrowid  # refresh：把生成的主键填回对象
    return db_hero


@app.get("/heroes/", response_model=list[HeroPublic])
def read_heroes(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
):
    """列表查询，响应模型会把每行的 secret_name 过滤掉。"""
    rows = session.execute(
        "SELECT * FROM hero ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    return [_row_to_hero(row) for row in rows]


@app.get("/heroes/{hero_id}", response_model=HeroPublic)
def read_hero(hero_id: int, session: SessionDep):
    """按主键查单个，相当于 session.get(Hero, hero_id)。"""
    row = session.execute("SELECT * FROM hero WHERE id = ?", (hero_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Hero not found")
    return _row_to_hero(row)


@app.patch("/heroes/{hero_id}", response_model=HeroPublic)
def update_hero(hero_id: int, hero: HeroUpdate, session: SessionDep):
    """局部更新：只改客户端真正传了的字段。"""
    row = session.execute("SELECT * FROM hero WHERE id = ?", (hero_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Hero not found")
    hero_db = _row_to_hero(row)
    # exclude_unset=True 是关键：没传的字段不进字典，不会覆盖旧值。
    hero_data = hero.model_dump(exclude_unset=True)
    for field in ("name", "secret_name"):
        if field in hero_data and hero_data[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null")
    for key, value in hero_data.items():  # 相当于 sqlmodel_update(hero_data)
        setattr(hero_db, key, value)
    session.execute(
        "UPDATE hero SET name = ?, age = ?, secret_name = ? WHERE id = ?",
        (hero_db.name, hero_db.age, hero_db.secret_name, hero_id),
    )
    session.commit()
    return hero_db


@app.delete("/heroes/{hero_id}")
def delete_hero(hero_id: int, session: SessionDep):
    """删除单个：查不到 404，删完提交。"""
    row = session.execute("SELECT id FROM hero WHERE id = ?", (hero_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Hero not found")
    session.execute("DELETE FROM hero WHERE id = ?", (hero_id,))
    session.commit()
    return {"ok": True}
