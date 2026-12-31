# 运行：python weekly-lab/week11/main.py
"""阶段 2 / 第 11 周：Docker 部署。

对应周记：docs/weekly/WEEK11.md
要点：镜像只装运行需要的东西，非 root 运行，配置走环境变量；
这里用纯标准库拼一份最小 Dockerfile 并自检关键项。
"""


def dockerfile(port: int = 8000) -> str:
    return "\n".join([
        "FROM python:3.12-slim",
        "WORKDIR /app",
        "COPY pyproject.toml ./",
        "COPY app ./app",
        "COPY docs/knowledge ./docs/knowledge",
        "RUN pip install --no-cache-dir .",
        "USER app",
        f"EXPOSE {port}",
        'CMD ["python", "-m", "uvicorn", "app:app",'
        f' "--host", "0.0.0.0", "--port", "{port}"]',
    ])


def check(text: str) -> list[str]:
    """返回缺失项：非 root、端口、启动命令一个不能少。"""
    missing = []
    if "USER app" not in text:
        missing.append("非 root 用户")
    if "EXPOSE" not in text:
        missing.append("EXPOSE 端口")
    if "uvicorn" not in text:
        missing.append("启动命令")
    return missing


def main() -> None:
    text = dockerfile()
    assert check(text) == []
    assert check("FROM python:3.12-slim") != []
    print("断言通过：第 11 周 Dockerfile 关键项自检")


if __name__ == "__main__":
    main()
