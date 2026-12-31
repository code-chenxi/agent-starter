# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/29-dependencies-classes-as-dependencies/main.py
"""阶段 1-29：类作为依赖。

依赖的关键不是“函数”，而是“可调用对象”。
类被调用时就是在创建实例，所以类也能当依赖：
__init__ 的参数由框架从请求里取，造好的实例注入接口。
好处是拿到的是有属性、有类型提示的对象，而不是裸 dict。
"""

from typing import Annotated, Any

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]


# 对照组：上一节的函数版依赖，返回 dict，编辑器不知道里面有什么键。
async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}


@app.get("/items-dict/")
async def read_items_dict(commons: Annotated[dict, Depends(common_parameters)]):
    return commons


@app.get("/users-dict/")
async def read_users_dict(commons: Annotated[dict, Depends(common_parameters)]):
    return commons


# 类为什么能当依赖的小片段：调用类 = 创建实例，类本身就是可调用对象。
class Cat:
    def __init__(self, name: str):
        self.name = name


fluffy = Cat(name="Mr Fluffy")  # 这里“调用”了 Cat，得到一个实例


# 类版依赖：参数写在 __init__ 里，存成属性供接口按名取用。
class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit


# 完整写法：类型写一遍给编辑器看，Depends 里再写一遍给框架用。
@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    # 用 skip/limit 对假数据切片，模拟分页。
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response


# 类型注解其实不参与框架逻辑，写 Any 也能跑，只是失去了补全和检查。
@app.get("/items-any/")
async def read_items_any(commons: Annotated[Any, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response


# 不用 Annotated 的旧写法：Depends 放在默认值位置，效果相同。
@app.get("/items-legacy/")
async def read_items_legacy(
    commons: CommonQueryParams = Depends(CommonQueryParams),
):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response


# 快捷写法：依赖就是参数类型本身时，Depends() 可以不带参数，
# 框架会按注解里的类去创建实例，少写一遍类名。
@app.get("/items-shortcut/")
async def read_items_shortcut(commons: Annotated[CommonQueryParams, Depends()]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
