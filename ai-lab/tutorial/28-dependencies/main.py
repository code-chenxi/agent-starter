# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/28-dependencies/main.py
"""阶段 1-28：依赖注入入门。

把多个接口共用的逻辑（这里是公共查询参数）抽成一个函数，
接口用 Depends 声明“我需要它”，框架在进接口前先执行它，
再把返回值塞进对应参数。依赖本身长得就像没有装饰器的接口函数。
"""

from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()


# 依赖函数：参数就是查询参数 q/skip/limit，返回值随意，这里给 dict。
async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}


# Depends 里只传函数本身，不要加括号调用它——调用时机归框架管。
@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons


@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    # 同一份逻辑第二个接口直接复用，不用复制参数声明。
    return commons


# 把 Annotated[...] 存成类型别名，之后每个接口只写一个名字。
# 这是普通 Python 技巧，类型信息还在，编辑器补全不受影响。
CommonsDep = Annotated[dict, Depends(common_parameters)]


@app.get("/items-alias/")
async def read_items_alias(commons: CommonsDep):
    return commons


@app.get("/users-alias/")
async def read_users_alias(commons: CommonsDep):
    return commons


# 依赖和接口的 async / def 可以任意搭配，框架会各自正确调度：
# 下面是普通 def 依赖配 async 接口。
def common_parameters_sync(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}


@app.get("/items-sync-dep/")
async def read_items_sync_dep(
    commons: Annotated[dict, Depends(common_parameters_sync)],
):
    return commons


# 反过来：async 依赖配普通 def 接口同样没问题。
@app.get("/items-sync-endpoint/")
def read_items_sync_endpoint(commons: CommonsDep):
    return commons
