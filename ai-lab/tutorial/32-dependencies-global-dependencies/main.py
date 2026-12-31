# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/32-dependencies-global-dependencies/main.py
"""阶段 1-32：全局依赖。

把 dependencies 写进 FastAPI(...) 构造参数，
这组依赖会对应用里每一个接口生效，适合统一校验。
注意：连本想公开的接口也会被罩住，真实项目里要提前规划分域，
比如把健康检查、登录放到不带全局依赖的另一个应用/路由组里。
"""

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException


# 校验函数和上一节一样：看请求头，不对就抛异常拦截。
async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    # 全局依赖的返回值同样没人接收，写不写 return 都不影响校验。
    return x_key


# 关键一行：依赖挂在应用上，而不是某个接口的装饰器上。
app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])


@app.get("/items/")
async def read_items():
    # 函数里什么都没声明，但请求进来前已先过两道全局校验。
    return [{"item": "Portal Gun"}, {"item": "Plumbus"}]


@app.get("/users/")
async def read_users():
    # 这个接口同样被全局依赖罩住，缺请求头一样会被拦。
    return [{"username": "Rick"}, {"username": "Morty"}]
