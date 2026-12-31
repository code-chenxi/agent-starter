# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/36-fastapi-cli/main.py
"""阶段 2 / 36-fastapi-cli：用 fastapi 命令跑应用。

这一节没有新 API，讲的是命令行工具本身，所以代码只放一个最小应用，
命令和配置都写在这里和注释里。CLI 随 `uv add "fastapi[standard]"` 一起装，
内部实际干活的是 Uvicorn 这个 ASGI 服务器。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/36-fastapi-cli/main.py`
"""

import os

from fastapi import FastAPI

# 两个命令的区别：
# - fastapi dev：开发模式，改代码自动重载，只监听 127.0.0.1（本机）。
#   自动重载费资源也不够稳，只适合本地开发。
# - fastapi run：生产模式，不重载，监听 0.0.0.0（所有网卡），
#   容器里一般就这么跑；HTTPS 通常交给上层的终止代理处理。
#
# CLI 默认自己找应用：假设应用是 main.py 里名为 app 的对象。
# 找不到或结构特殊时，推荐在 pyproject.toml 里写明入口点
# （本练习不动 ai-lab 的 pyproject.toml，这里只作示例）：
#
#     [tool.fastapi]
#     entrypoint = "main:app"
#
# 这等价于执行 `from main import app`；若代码在 backend/main.py 里，
# 就写 entrypoint = "backend.main:app"，等价于 `from backend.main import app`。
# 临时指定也可以（在 ai-lab 里照着敲就带本节路径）：
# `uv run fastapi dev advanced/36-fastapi-cli/main.py`；
# 通用项目里也可用 --entrypoint <模块>:<变量> 指定，
# 但每次都要记得带参数，且编辑器扩展、部署平台等工具也找不到应用，
# 所以长期项目还是把 entrypoint 写进 pyproject.toml。

app = FastAPI()


@app.get("/")
def read_root():
    return {"message": "Hello World"}


@app.get("/env")
def read_env():
    # fastapi dev 在导入应用前会把 FASTAPI_ENV 设为 development
    # （已经设过就不覆盖，方便自己给 staging 之类的值）；
    # fastapi run 目前不改这个变量，想区分生产模式要自己显式设置。
    # 约定取值就是 development / production 两个。
    # 用 fastapi dev 启动后访问 /env，就能看到这里读到的值。
    return {"FASTAPI_ENV": os.getenv("FASTAPI_ENV")}
