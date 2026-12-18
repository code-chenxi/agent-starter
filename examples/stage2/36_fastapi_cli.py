"""阶段2 36-fastapi-cli：fastapi dev/run 命令（本地模拟，未真启动服务器）。

本机 venv 只有 fastapi 本体、没装 fastapi[standard]，直接跑 fastapi 命令
会提示安装；这里打印命令对照与等价 uvicorn 写法，不真起服务、不占端口。
运行：.venv-learning/bin/python examples/stage2/36_fastapi_cli.py
"""
import importlib.util

COMMANDS = [
    ("fastapi dev app.py", "开发模式：自动重载，默认 127.0.0.1:8000"),
    ("fastapi run app.py", "生产模式：不重载，默认 0.0.0.0:8000"),
    ("fastapi dev --port 8080", "指定端口；--host 指定监听地址"),
    ("uvicorn app:app --reload", "等价的 uvicorn 写法（dev ≈ 带 reload 的 uvicorn）"),
]

if __name__ == "__main__":
    print("uvicorn 是否已装:", bool(importlib.util.find_spec("uvicorn")))
    for cmd, desc in COMMANDS:
        print(f"{cmd:32} # {desc}")
    print("安装：pip install 'fastapi[standard]'（含 uvicorn 与 CLI 依赖）")
    print("注意：本示例没有真启动任何服务器")
