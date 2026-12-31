# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/50-debugging/main.py
"""阶段 1 第 50 节：调试。

把 uvicorn.run 写进应用文件并用 __main__ 守卫，
这样既能直接运行本文件启动服务（方便编辑器断点调试），
被其他文件 import 时又不会误启动服务器。
"""

import logging

import uvicorn
from fastapi import FastAPI

# 基础日志配置：调试时先靠日志看请求走到哪一步。
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()


@app.get("/")
def root():
    """在 b 那一行打断点，直接运行本文件即可在调试器里停住看变量。"""
    a = "a"
    b = "b" + a
    logger.info("root called, b=%s", b)
    return {"hello world": b}


@app.get("/debug/calc")
def debug_calc(x: int = 1, y: int = 2):
    """带参数的小接口，方便练习单步执行和查看局部变量。"""
    total = x + y  # 断点打这里，观察 x、y、total 的值
    logger.info("calc x=%s y=%s total=%s", x, y, total)
    return {"x": x, "y": y, "total": total}


# 直接运行本文件时 __name__ 是 "__main__"，于是启动服务器；
# 被 import 时 __name__ 是模块名，这段不会执行。
# VS Code 选 “Python: Current File” 调试配置、PyCharm 右键 Debug 本文件，
# 都会走这条路径，断点即可命中。
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
