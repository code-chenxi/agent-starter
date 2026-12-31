FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /home/app --create-home app

COPY pyproject.toml ./
COPY app ./app
COPY docs/knowledge ./docs/knowledge

RUN python -m pip install --no-cache-dir . \
    && install -d -o app -g app -m 0750 /data

USER app

ENV AGENT_DATABASE_PATH=/data/agent.db \
    AGENT_KNOWLEDGE_DIR=/app/docs/knowledge

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).read()"]

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
