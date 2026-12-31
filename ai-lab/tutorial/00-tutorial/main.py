# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/00-tutorial/main.py
"""阶段 1 / 00-tutorial：教程总览节的最小示例。

这一节文档里没有 Python 代码，只有命令行说明：
- 用 uv 建项目并添加 fastapi[standard]（本仓库 ai-lab 已这样配好）；
- 把示例代码放进 main.py 后，在 ai-lab 目录执行顶部第一行注释里的
  `uv run fastapi dev tutorial/00-tutorial/main.py`（必须带路径，
  ai-lab 根目录没有默认 main.py）即可起开发服务器，
  默认监听 http://127.0.0.1:8000 。
所以这里只放一个最小应用，后续每一节的 main.py 顶部第一行注释
都写了本节带路径的运行命令，照着敲即可单独运行验证。
"""

from fastapi import FastAPI

# 应用实例必须叫 app（或在 pyproject.toml 里配 entrypoint 指向它），
# fastapi dev 才能自动找到并启动它。
app = FastAPI()


@app.get("/")
async def root():
    # 访问根路径时返回这段 JSON，顺带确认服务确实起来了；
    # 交互式文档在 /docs，OpenAPI 描述在 /openapi.json。
    return {"message": "Hello World"}
