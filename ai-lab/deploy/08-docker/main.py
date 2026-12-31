# 运行：python ai-lab/deploy/08-docker/main.py
"""部署 08-docker：本地生成并校验 Dockerfile/compose 文本。

注意：当前虚拟机无 Docker，本示例未真正构建镜像，只校验配置文本。
"""

DOCKERFILE = """FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir fastapi uvicorn
COPY app.py ./
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
"""

COMPOSE = """services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
    restart: unless-stopped
"""

DOCKERIGNORE = ".git\n.venv\n__pycache__\n.env\n"


def main() -> None:
    print("== Dockerfile（模拟生成，未真构建：虚拟机无 Docker）==")
    print(DOCKERFILE)
    print("== docker-compose 片段 ==")
    print(COMPOSE)
    print("== .dockerignore ==")
    print(DOCKERIGNORE)

    # 校验关键点
    assert "python:3.12-slim" in DOCKERFILE, "基础镜像应固定版本"
    assert "0.0.0.0" in DOCKERFILE, "容器内必须绑 0.0.0.0"
    assert "USER appuser" in DOCKERFILE, "应非 root 运行"
    assert ".env" not in DOCKERFILE, "密钥文件不能进镜像"
    # 依赖层在代码层之前（层缓存）
    assert DOCKERFILE.index("pip install") < DOCKERFILE.index("COPY app.py")
    assert "${LLM_API_KEY}" in COMPOSE, "密钥运行时注入"
    print("断言通过：Dockerfile 关键指令齐全（未构建镜像）")


if __name__ == "__main__":
    main()
