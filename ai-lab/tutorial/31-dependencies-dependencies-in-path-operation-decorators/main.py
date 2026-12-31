# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/31-dependencies-dependencies-in-path-operation-decorators/main.py
"""阶段 1-31：装饰器中的依赖。

有些依赖只做校验、不需要把返回值给接口用（比如验请求头）。
这时把 Depends 写进装饰器的 dependencies 列表：
照样执行、照样能抛异常拦截，但返回值直接丢弃，
接口函数里也不用留一个没人用的参数。
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()


# 纯校验型依赖：只看 X-Token 对不对，不对就抛 400 拦下请求。
async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


# 这个依赖有返回值，但在装饰器里用时返回值会被忽略，
# 同一个函数在别处当普通依赖时返回值照样能用。
async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key


# 两个校验都挂在装饰器上，接口函数本身一个参数都不用写。
# 依赖里声明的请求头、子依赖、异常，处理方式和普通依赖完全一样。
@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]


# 已有的 Annotated 别名也能直接放进 dependencies 列表复用，
# 不必再写一遍 Depends(verify_key)。
VerifiedKey = Annotated[str, Depends(verify_key)]


@app.get("/items-alias/", dependencies=[Depends(verify_token), VerifiedKey])
async def read_items_alias():
    return [{"item": "Foo"}, {"item": "Bar"}]


# 对照：需要用到返回值时，就回到参数里声明的普通写法。
@app.get("/items-with-key/")
async def read_items_with_key(x_key: VerifiedKey):
    return {"items": [{"item": "Foo"}, {"item": "Bar"}], "x_key": x_key}
