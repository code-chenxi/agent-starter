# 运行（在 ai-lab 目录下执行）：uv run fastapi dev stage1/01-first-steps/main.py
"""阶段1 / 01-first-steps：创建应用与第一个接口。

文档反复展示的其实是同一个最小例子，这里按步骤拆开注释；
另外补上文档提到的普通 def 版本，用另一条路由与 async 版共存。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev stage1/01-first-steps/main.py`
（或把本文件当作 main.py 后直接 `uv run fastapi dev`）。
"""

# 步骤1：从 fastapi 包里导入 FastAPI 类，它是整个应用的入口。
from fastapi import FastAPI

# 步骤2：实例化出应用对象 app；后面所有路由都挂在它身上，
# 框架也靠这个变量名发现应用（也可在 pyproject.toml 里配 entrypoint，
# 本质都是指向某个模块里的 app，例如 `from main import app`）。
app = FastAPI()


# 步骤3：用装饰器声明一条“路径操作”——GET 方法 + 根路径 "/"。
# 装饰器把下面的函数注册成处理该请求的处理器，类似 Spring 的 @GetMapping。
@app.get("/")
async def root():
    # 步骤4/5：路径操作函数可以是 async def；直接 return 一个 dict，
    # 框架会自动把它序列化成 JSON 响应（也能返回 list、str、模型等）。
    return {"message": "Hello World"}


# 文档还提到：路径操作函数写成普通 def 也完全可以，
# 框架会把它放进线程池执行。为避免和上面的 "/" 冲突，这里换一条路径演示。
@app.get("/sync-root")
def sync_root():
    # 返回值处理方式与 async 版一致，区别只在执行方式。
    return {"message": "Hello World"}
