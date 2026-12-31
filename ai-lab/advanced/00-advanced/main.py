# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/00-advanced/main.py
"""阶段 2 / 00-advanced：高级用户指南总览。

这一节是总览页，文档里没有任何代码：它只是说明后面这些章节是
教程主线之外的补充选项与配置，默认你已经掌握阶段 1的核心概念，
遇到具体用例时再去对应章节找方案。所以这里只写一个最小 app，
把“高级指南入口”演示出来，真正的知识点在 01 之后的各节里。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/00-advanced/main.py`
"""

from fastapi import FastAPI

# 最小应用：和阶段 1一样，app 就是全部路由的挂载点。
app = FastAPI()


@app.get("/")
async def advanced_guide_home():
    # 总览页没有要演示的接口行为，这里返回一个入口说明，
    # 顺便列出紧接着的几节，方便对照文档目录往下学。
    return {
        "message": "这里是高级用户指南的入口，先掌握阶段 1教程再往下看",
        "next_sections": [
            "01-stream-data",
            "02-path-operation-advanced-configuration",
            "03-additional-status-codes",
            "04-response-directly",
            "05-custom-response",
            "06-additional-responses",
            "07-response-cookies",
            "08-response-headers",
            "09-response-change-status-code",
        ],
    }
