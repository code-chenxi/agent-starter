# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/18-extra-models/main.py
"""阶段 1-18 额外模型：入参/出参/存库各用一个模型，靠 model_dump 转换。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/18-extra-models/main.py
"""

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr, ValidationError

app = FastAPI()


# 三个模型各管一段：UserIn 收明文密码，UserInDB 存哈希后的密码，
# UserOut 对外返回、两个密码字段都没有。
class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None


class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None


class UserInDB(BaseModel):
    username: str
    hashed_password: str
    email: EmailStr
    full_name: str | None = None


# 假的哈希函数，只为演示流程，真实项目要用正经的密码哈希算法。
def fake_password_hasher(raw_password: str):
    return "supersecret" + raw_password


def fake_save_user(user_in: UserIn):
    hashed_password = fake_password_hasher(user_in.password)
    # model_dump() 把模型转成 dict，** 再把 dict 解包成关键字参数；
    # 多出来的 password 字段 UserInDB 不认识会被忽略（默认 extra 行为），
    # hashed_password 作为额外关键字参数补进去。
    user_in_db = UserInDB(**user_in.model_dump(), hashed_password=hashed_password)
    print("User saved! ..not really")
    return user_in_db


# response_model=UserOut 保证返回时 hashed_password 也不会泄露。
@app.post("/user/", response_model=UserOut)
async def create_user(user_in: UserIn):
    user_saved = fake_save_user(user_in)
    return user_saved


# 文档里 model_dump 的一串小片段，这里收进一个函数逐步演示，
# 导入本文件时不会执行，想看效果直接调用 model_dump_demo()。
def model_dump_demo() -> dict:
    # 先造一个入参模型实例。
    user_in = UserIn(username="john", password="secret", email="john.doe@example.com")
    # model_dump() 得到普通 dict，字段和值一一对应。
    user_dict = user_in.model_dump()
    print(user_dict)

    # 直接拿这个 dict 去建 UserInDB 会失败：缺 hashed_password 必填字段
    # （dict 里的 password 它不认识）。把错误接住，看清缺的是什么。
    error = None
    try:
        UserInDB(**user_dict)
    except ValidationError as exc:
        error = str(exc)

    # 补上 hashed_password 后就能建了；下面三种写法等价：
    # 1) 解包 dict + 额外关键字参数（fake_save_user 里用的就是这种）。
    by_unpack = UserInDB(**user_dict, hashed_password="supersecretsecret")
    # 2) 不先存变量，一行完成 dump + 解包 + 补字段。
    by_one_line = UserInDB(
        **user_in.model_dump(), hashed_password="supersecretsecret"
    )
    # 3) 逐个字段手写传参，啰嗦但最直白。
    by_hand = UserInDB(
        username=user_dict["username"],
        hashed_password="supersecretsecret",
        email=user_dict["email"],
        full_name=user_dict["full_name"],
    )
    return {
        "user_dict": user_dict,
        "missing_field_error": error,
        "by_unpack": by_unpack,
        "by_one_line": by_one_line,
        "by_hand": by_hand,
    }


# ---- 减少重复：公共字段抽到基类，三个模型继承 ----


class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None


class UserInV2(UserBase):
    password: str


# 出参模型和基类字段完全一样，pass 即可，不用重写。
class UserOutV2(UserBase):
    pass


class UserInDBV2(UserBase):
    hashed_password: str


def fake_save_user_v2(user_in: UserInV2):
    hashed_password = fake_password_hasher(user_in.password)
    user_in_db = UserInDBV2(**user_in.model_dump(), hashed_password=hashed_password)
    print("User saved! ..not really")
    return user_in_db


# 和 /user/ 做同一件事，只是模型换成继承版，对照着看省了多少重复字段。
@app.post("/user/v2/", response_model=UserOutV2)
async def create_user_v2(user_in: UserInV2):
    user_saved = fake_save_user_v2(user_in)
    return user_saved


# ---- 联合类型响应：同一个接口可能返回两种模型 ----


class BaseItem(BaseModel):
    description: str
    type: str


class CarItem(BaseItem):
    type: str = "car"


class PlaneItem(BaseItem):
    type: str = "plane"
    size: int


items = {
    "item1": {"description": "All my friends drive a low rider", "type": "car"},
    "item2": {
        "description": "Music is my aeroplane, it's my aeroplane",
        "type": "plane",
        "size": 5,
    },
}


# response_model 写联合类型：框架按顺序尝试匹配，
# item2 带 size 字段会匹配 PlaneItem，item1 匹配 CarItem。
# 联合类型在普通变量注解里也是这个写法：some_variable: PlaneItem | CarItem
some_variable: PlaneItem | CarItem = CarItem(
    description="All my friends drive a low rider"
)


@app.get("/items/{item_id}", response_model=PlaneItem | CarItem)
async def read_item(item_id: str):
    return items[item_id]


# ---- 模型列表响应 ----


class Item(BaseModel):
    name: str
    description: str


item_list = [
    {"name": "Foo", "description": "There comes my hero"},
    {"name": "Red", "description": "It's my aeroplane"},
]


# response_model=list[Item]：返回 dict 列表，逐个按 Item 校验输出。
@app.get("/items/", response_model=list[Item])
async def read_items():
    return item_list


# ---- 任意 dict 响应：键不固定、但值的类型固定 ----


# dict[str, float] 表示"键是字符串、值是浮点数"的任意字典，
# 适合权重表这类键名事先定不下来的数据。
@app.get("/keyword-weights/", response_model=dict[str, float])
async def read_keyword_weights():
    return {"foo": 2.3, "bar": 3.4}
