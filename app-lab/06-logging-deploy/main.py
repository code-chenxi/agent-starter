# 运行：python app-lab/06-logging-deploy/main.py
"""阶段 2 应用开发 · 06：日志、错误处理与部署（纯标准库，含 WEEK11）。

三件事：结构化 JSON 日志带 request_id 且脱敏、统一错误信封
code/message/request_id、Dockerfile/Compose 关键项自检。
对应项目：app/observability/logging.py 的 log_event、
app/core/errors.py 的 ErrorSpec、app/deployment/checks.py 的
validate_deployment_files() / smoke_deployment()，及根目录
Dockerfile 与 compose.yaml。
"""

import io
import json
import logging

SENSITIVE = {"api_key", "token", "password", "authorization"}


def log_event(logger: logging.Logger, event: str, **fields) -> None:
    """一条日志一个 JSON 对象；敏感键打码，方便按 request_id 过滤。"""
    safe = {k: ("***" if k in SENSITIVE else v) for k, v in fields.items()}
    logger.info(json.dumps({"event": event, **safe}, ensure_ascii=False))


def error_envelope(code: str, message: str, request_id: str) -> dict:
    """HTTP 与流式共用同一错误形状，调用方只写一套分支。"""
    return {"error": {"code": code, "message": message,
                      "request_id": request_id}}


def health() -> dict:
    """存活探针：只答进程活着，不查依赖（查依赖是 /ready 的事）。"""
    return {"status": "ok"}


def readiness(checks: dict[str, bool]) -> tuple[int, dict]:
    """就绪探针：依赖全好才 200，否则 503 让流量先别进来。"""
    ok = all(checks.values())
    return (200 if ok else 503), {"ready": ok, "checks": checks}


def dockerfile(port: int = 8000) -> str:
    return "\n".join([
        "FROM python:3.12-slim-bookworm",
        "WORKDIR /app",
        "COPY pyproject.toml ./",
        "COPY app ./app",
        "COPY docs/knowledge ./docs/knowledge",
        "RUN python -m pip install --no-cache-dir .",
        "USER app",  # 非 root：构建完立刻降权
        f"EXPOSE {port}",
        'HEALTHCHECK CMD ["python", "-c", "urllib.request.../health"]',
        'CMD ["python", "-m", "uvicorn", "app:app",'
        f' "--host", "0.0.0.0", "--port", "{port}"]',
    ])


def check_dockerfile(text: str) -> list[str]:
    missing = []
    if "USER app" not in text:
        missing.append("非 root 用户")
    if "EXPOSE" not in text:
        missing.append("EXPOSE 端口")
    if "HEALTHCHECK" not in text:
        missing.append("健康检查")
    if "sk-" in text or "API_KEY=" in text:
        missing.append("密钥进了镜像")
    return missing


def main() -> None:
    stream = io.StringIO()
    logger = logging.getLogger("demo")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    log_event(logger, "agent.run", request_id="req-1", tool="calculator",
              api_key="sk-should-not-appear")
    line = json.loads(stream.getvalue())
    assert line["request_id"] == "req-1" and line["api_key"] == "***"
    assert "sk-should-not-appear" not in stream.getvalue()
    env = error_envelope("PERSISTENCE_ERROR", "存储不可用", "req-1")
    assert env["error"]["code"] == "PERSISTENCE_ERROR"
    assert health() == {"status": "ok"}
    assert readiness({"db": True})[0] == 200
    assert readiness({"db": False})[0] == 503
    assert check_dockerfile(dockerfile()) == []
    assert check_dockerfile("FROM python:3.12-slim") != []
    print("断言通过：JSON 日志脱敏、错误信封、存活/就绪、Dockerfile 自检")
    print("真实校验：python -m app.deployment（见 docs/weekly/WEEK11.md）")


if __name__ == "__main__":
    main()
