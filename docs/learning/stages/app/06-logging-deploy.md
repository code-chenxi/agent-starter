# 06 日志、错误处理与部署（Docker）

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套参考：`app-lab/06-logging-deploy/main.py`（`python app-lab/06-logging-deploy/main.py`）。动手对象：根目录 `Dockerfile`、`compose.yaml`、`app/observability/`、`app/core/errors.py`、`app/core/error_handlers.py`。

> 本篇是任务单，不讲概念：中间件、错误处理与 Docker 部署已在阶段 1 学完（回链见下）。本篇的任务是把自己的项目真正用 Docker 部署起来并验证：冷构建、启动、真实请求、重启不丢数据。

## 目标

- 用 Docker 把 `app/` 冷构建成镜像并以 Compose 启动，非 root 运行、数据持久化；
- 发布端口只绑本地，密钥只从环境注入，不进镜像与 Compose 字面量；
- 部署后能自动确认服务活着且业务通：健康检查 + 一次真实请求冒烟；
- 日志为结构化 JSON 带 request_id 且脱敏，错误统一信封。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例**：`python app-lab/06-logging-deploy/main.py`，确认日志脱敏、错误信封、存活/就绪、Dockerfile 自检四组断言都过。
2. **逐行核对部署文件**：读根目录 `Dockerfile` 与 `compose.yaml`（参照代码示例），每行说出它防什么问题；对照 `.dockerignore` 查 `.env`、数据库文件、`.venv` 有无漏项；确认镜像只装运行需要的东西、以非 root 用户运行、健康检查已定义。
3. **冷构建**：在干净环境（或 `docker build --no-cache`）构建镜像，确认不依赖本地缓存也能成功；构建上下文里搜不到密钥与真实数据库。
4. **Compose 启动**：`docker compose up -d` 后看日志确认正常启动；确认 SQLite 数据在命名卷（如 `/data`）、发布端口只绑 `127.0.0.1`、环境变量从本地环境注入而非写死在 Compose 里。
5. **冒烟验证**：先探 `/health`，再发一次真实业务请求并核对结果（不只看存活）；故意发一个坏请求，确认错误是统一信封（code/message/request_id），响应里没有堆栈与密钥。
6. **重启不丢数据**：写入一条数据后 `docker compose restart`、再 `docker compose down && docker compose up -d` 重建容器，确认数据还在；改一个环境变量后重建容器（不是只 restart）确认新值生效。
7. **查日志**：从容器日志里按 request_id 串起一次完整请求，确认是结构化 JSON、敏感字段已脱敏；跑项目部署校验（`python -m app.deployment`）看静态检查报告逐项过。
8. **写明边界**：把公网暴露还缺什么（鉴权、TLS、限流、多 worker 下进程内状态的限制，衔接第 05 篇盘点表）写进部署说明；没有 Docker 的机器上未验的项诚实标注，不假装验过。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [Docker 部署](../stage3/08-docker.md)——官方部署章的 Docker 接法；
- [服务器与 Worker](../stage3/07-server-workers.md)——worker 数与进程内状态的关系；
- [中间件](../stage1/39-middleware.md)、[错误处理](../stage1/24-handling-errors.md)——request_id、日志与错误信封挂在哪一层。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

配套示例 `app-lab/06-logging-deploy/main.py` 节选：

```python
SENSITIVE = {"api_key", "token", "password", "authorization"}


def log_event(logger: logging.Logger, event: str, **fields) -> None:
    """一条日志一个 JSON 对象；敏感键打码，方便按 request_id 过滤。"""
    safe = {k: ("***" if k in SENSITIVE else v) for k, v in fields.items()}
    logger.info(json.dumps({"event": event, **safe}, ensure_ascii=False))


def error_envelope(code: str, message: str, request_id: str) -> dict:
    """HTTP 与流式共用同一错误形状，调用方只写一套分支。"""
    return {"error": {"code": code, "message": message,
                      "request_id": request_id}}
```

项目代码 `app/core/errors.py` 节选：

```python
@dataclass(frozen=True, slots=True)
class ErrorSpec:
    status_code: int
    code: str
    message: str

    def to_detail(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}

    def to_envelope(self, request_id: str) -> dict[str, dict[str, str]]:
        return {
            "error": {
                **self.to_detail(),
                "request_id": request_id,
            }
        }

    def to_http_exception(self) -> HTTPException:
        return HTTPException(
            status_code=self.status_code,
            detail=self.to_detail(),
        )
```

项目文件 `Dockerfile` 节选：

```dockerfile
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
```

项目文件 `compose.yaml` 节选：

```yaml
    volumes:
      - agent-data:/data
    read_only: true
    tmpfs:
      - /tmp:size=64m,mode=1777
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    restart: unless-stopped
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).read()"
      interval: 15s
      timeout: 3s
      start_period: 10s
      retries: 3

volumes:
  agent-data:
```

## 验收标准

- [ ] 冷构建成功，镜像非 root 运行，凭据不进镜像与 Compose 字面量；
- [ ] Compose 启动后 `/health` 与一次真实业务请求冒烟都通，结果核对无误；
- [ ] SQLite 在命名卷，容器重启与重建后数据保留；
- [ ] 发布端口只绑 `127.0.0.1`，公网缺口（鉴权/TLS/限流）明写为限制；
- [ ] 日志结构化 JSON、带 request_id、敏感字段脱敏；错误统一信封、无堆栈外泄；
- [ ] 部署校验报告逐项过；未在有 Docker 的机器上验的项已诚实标注；
- [ ] 参考示例断言全过。

## 进阶任务

- 监控日志：结构化日志带请求 id，能按 id 串起一次请求的全部日志。
- 健康检查与指标：`/health` 之外暴露简单指标（请求数、错误数、耗时），部署后能看。
- 限流：给公开接口加速率限制，超限返回 429，并写测试。
- 发布回滚：记录每次部署版本，出问题能一键回到上一版。

验收：一次请求日志可追踪；压测触发 429；能说清回滚步骤并演练一次。

## 常见坑

- 密钥进镜像/Compose 字面量；`.dockerignore` 漏 `.env`、数据库、`.venv`。
- 以 root 运行；数据写容器可写层，删容器丢数据。
- 端口绑 `0.0.0.0` 把未鉴权接口暴露公网。
- 只查 `/health` 就宣布成功；健康检查指向就绪探针导致重启循环。
- 改环境变量只 `restart` 不重建容器；卷属主不对非 root 写不进。
- 日志记密钥与完整参数；错误把堆栈原样返回调用方。
- 指标标签无界（路径/用户 id 入标签）；成本估算当账单对账。
- 本地构建命中缓存就以为没问题；干净环境冷构建才算数。

## 加深：Docker 部署与 CI

部署不是「能跑起来」，而是**可重复、可回滚、可观测**：同一提交构建出的镜像行为一致，出问题能退回上一版，上线后能从日志与健康检查判断死活。

### 镜像与流水线要点

| 环节 | 做法 | Spring/Java 对照 |
|---|---|---|
| 多阶段构建 | 构建层装依赖，运行层只带产物与运行时 | Maven 打包层 + JRE 运行层 |
| 依赖缓存 | 先拷 `pyproject.toml`/`uv.lock` 装依赖，再拷源码 | 先拷 `pom.xml` 预热本地仓库 |
| 非 root 运行 | 镜像内建普通用户 | 同理，容器逃逸降权 |
| 健康检查 | `/health` 只查进程与关键依赖，不查业务 | Actuator `/actuator/health` |
| CI 门禁 | lint → 测试 → 构建镜像 → 冒烟，任一红不许合并 | Jenkins/GitHub Actions 同构 |

### 动手任务

1. 冷构建计时：清缓存构建一次、改一行源码再构建一次，确认依赖层命中缓存，两次时间都记下来；
2. 给 CI 加冒烟：镜像启动后轮询 `/health` 到 200，再打一个真实接口，失败则流水线红；
3. 演练回滚：记下当前镜像 tag，部署上一版 tag，验证数据卷里的对话不丢、接口恢复；
4. 检查镜像内容：`docker history` 与文件清单里没有 `.env`、测试数据、本地数据库；
5. 日志验收：容器日志是结构化单行、带 request_id，`docker logs` 能按一次请求串起全链路。

### 验收标准

- [ ] 冷构建与增量构建时间有记录，增量明显更快；
- [ ] CI 红（测试失败或冒烟失败）时合并被挡；
- [ ] 回滚演练完成且数据不丢；
- [ ] 镜像内无密钥与本地数据，进程非 root；
- [ ] 健康检查能区分「进程活着」与「依赖可用」。

<details class="fold-quote"><summary>补充：tag 为什么不用 latest</summary>

`latest` 是可变指针，今天和明天的 `latest` 不是同一个镜像，回滚时不知道退到哪。部署用不可变 tag（版本号或提交短哈希），`latest` 只作方便拉取的别名。出了事故先问「线上跑的是哪个 tag」，答不上来就是部署失控。

</details>
