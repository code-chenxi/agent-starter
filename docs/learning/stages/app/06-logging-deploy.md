# 阶段 2 应用开发 · 06：日志、错误处理与部署（Docker）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`app-lab/06-logging-deploy/main.py`（纯标准库，`python app-lab/06-logging-deploy/main.py`）。项目落点：`app/observability/`、`app/core/errors.py`、`app/core/error_handlers.py`、`app/deployment/checks.py`、根目录 `Dockerfile` 与 `compose.yaml`。项目记录：[WEEK11 Docker 部署](../../../weekly/WEEK11.md)——本节含该周全部任务与验收要点。

## 本节目标

- 能输出结构化 JSON 日志，带 request_id 串起一次请求，且敏感信息脱敏；
- 能让所有错误用同一种可预期格式返回（code/message/request_id）；
- 给出一套可重复的容器部署：同样的输入，每次构建同样的镜像；
- SQLite 数据持久化，容器重启、重建都不丢；
- 带健康检查，部署后能自动确认服务真的活着且业务通；
- 本地暴露方式安全，不把未鉴权接口意外放到公网。

## 这篇学什么

应用写完只是开始：上线后出问题靠日志定位，调用方靠错误格式分支，部署靠镜像复现。这一节把三件事收口：可观测（日志）、契约（错误信封）、交付（Docker/Compose）。原 WEEK11 的部署部分与 WEEK4 的统一错误、WEEK10 的可观测性在这里汇合；Agent 专属的追踪与评估在阶段 3 第 07 节。

| 知识点 | 要弄清的问题 | 落点 |
|---|---|---|
| 结构化日志 | 为什么 JSON 一行一条、字段怎样定 | `app/observability/logging.py` 的 `log_event` |
| 请求关联 | 一次请求的日志怎样串起来 | `app/observability/context.py` 的 request_id 上下文 |
| 日志脱敏 | 什么永不进日志 | `log_event` 的敏感键处理；示例 `SENSITIVE` |
| 错误信封 | HTTP 与流式错误怎样统一 | `app/core/errors.py` 的 `ErrorSpec.to_envelope` |
| 镜像构建 | 只装运行需要的、非 root、密钥不进镜像 | 根目录 `Dockerfile` |
| Compose 运行 | 持久化卷、只绑本地、权限加固 | `compose.yaml` |
| 健康与冒烟 | 存活/就绪分工、业务探针 | `/health`、`/ready`、`app/deployment/checks.py` |
| 部署校验 | 文件静态查 + 活服务探活 | `validate_deployment_files()` / `smoke_deployment()` |

## 概念讲解

### 结构化日志：给机器读，也给人查

`print` 式日志上线后无法检索。项目用 `log_event(logger, level, event, **fields)` 输出单行 JSON：事件名稳定（如 `agent.run`、`shutdown.complete`），字段带 `request_id`、工具名、状态、耗时。`app/observability/context.py` 用 contextvar 把 request_id 绑在请求上下文上，中间件、Agent 循环、错误日志、工具日志共用同一个号，事后按号过滤就能还原一次请求全程。客户端传的 `X-Request-ID` 要先过 `normalize_request_id()` 校验，超长或含控制字符的标识会污染日志与响应头。

脱敏是硬纪律：密钥、token、密码、完整工具参数、原始响应体永不进日志。`log_event` 对敏感键打码，工具日志只记参数键不记参数值。查问题不需要秘密，日志系统被攻破时也不该连带泄露凭证。

指标与追踪是另外两件套：`app/observability/metrics.py` 的 `MetricsRegistry` 做有界维度计数（标签不能用路径、用户 id 这类无界值，内存随输入增长还泄漏信息），`/metrics` 暴露；任务追踪在阶段 3 第 07 节。日志、指标、追踪分工：日志答「发生了什么」，指标答「多严重/多频繁」，追踪答「一次任务的完整路径」。

### 统一错误信封：一种形状走天下

`app/core/errors.py` 的 `ErrorSpec` 把每个错误定义为状态码+稳定错误码+人读消息，`to_envelope(request_id)` 生成 `{"error": {"code", "message", "request_id"}}`；`app/core/error_handlers.py` 的 `register_error_handlers()` 把 HTTP 异常、校验失败、未预期异常都翻译成这一形状。流式接口中途失败也用同一三字段发 `error` 帧（阶段 3 第 03 节）。调用方只写一套分支：按 code 决定重试/改参/上报，按 request_id 报障。未预期异常对外只给通用消息，堆栈细节进带 request_id 的日志——把底层异常原样返回既泄漏内部信息，又让调用方依赖不稳定的文本。

### 镜像：只装运行需要的，非 root 运行

根目录 `Dockerfile` 逐行读：基础镜像 `python:3.12-slim-bookworm` 显式定版；只拷 `pyproject.toml`、`app/`、`docs/knowledge`（运行时需要的），不拷测试与文档全集；`pip install --no-cache-dir .` 装依赖；建系统用户 `app` 并提前建好 `/data` 改属主；`USER app` 降权后运行；`EXPOSE 8000`；`HEALTHCHECK` 探 `/health`；启动命令 uvicorn。密钥不进镜像：构建时拷进去或写进 Dockerfile，镜像一旦分发密钥跟着走——配置只从运行时环境注入（第 01 节归口）。`.dockerignore` 排除 `.env`、数据库、虚拟环境，既防泄露也缩小构建上下文；它与 `COPY` 要对照：被忽略又被 COPY 引用的文件会让构建直接失败。

构建缓存会掩盖问题：本地成功可能只是命中旧层。验证部署要在干净环境冷构建一次，缺文件缺依赖才暴露。

### Compose：持久化、加固、只绑本地

`compose.yaml` 的关键项：端口只绑 `127.0.0.1:8000`（未鉴权接口不意外暴露到局域网/公网；公网需要鉴权、TLS、限流、密钥管理的完整设计，不是改绑定地址就完事）；命名卷 `agent-data` 挂 `/data`，`AGENT_DATABASE_PATH=/data/agent.db` 指向卷内，容器删了数据还在，删数据必须是显式 `--volumes`；根文件系统只读 + tmpfs、capabilities 全丢弃、`no-new-privileges`；环境变量透传配置，改了要 `--force-recreate` 才生效（`restart` 不更新环境）；健康检查与镜像内一致。卷权限细节：命名卷首次挂载属主来自镜像 `/data`，镜像里没提前建好改属主，非 root 用户写不进库，表现为启动即持久化错误——先建目录、改属主、再降权。

### 验证：先查文件，再探活服务

`app/deployment/checks.py` 两档验证：`validate_deployment_files(root)` 静态查 Dockerfile/Compose/.dockerignore 的安全不变量（非 root、无密钥字面量、只绑本地、卷与加固齐全）；`smoke_deployment()` 对活服务发 `/health` 加一次真实 Agent 任务并核对结果。只查健康接口就宣布部署成功是常见误判：进程活着不等于业务通。存活与就绪也要分：`/health` 只答进程活着（给容器健康检查，依赖抖动不该触发重启循环），`/ready` 查依赖是否就绪（给流量接入判断）。

诚实标注未验项也是验收的一部分：WEEK11 时本环境无 Docker 守护进程，真实构建与容器重启未执行，验收清单对应项保持未勾，待有 Docker 的机器补验——不假装验过。

## 动手练习

1. 跑示例，确认日志脱敏、错误信封、存活/就绪、Dockerfile 自检四组断言；给自检加一条「端口只绑本地」的 Compose 检查。
2. 逐行读根目录 `Dockerfile` 与 `compose.yaml`，每行说出它防什么问题；对照 `.dockerignore` 查有无漏项。
3. 跑项目部署校验命令（见 WEEK11 记录的 `python -m app.deployment` 用法），看静态检查报告的每一项。
4. 在有 Docker 的机器上冷构建、启动、发一次真实请求、重启容器确认数据还在，把 WEEK11 未勾项补验。

## 常见坑

- 密钥进镜像/Compose 字面量；`.dockerignore` 漏 `.env`、数据库、`.venv`。
- 以 root 运行；数据写容器可写层，删容器丢数据。
- 端口绑 `0.0.0.0` 把未鉴权接口暴露公网。
- 只查 `/health` 就宣布成功；健康检查指向就绪探针导致重启循环。
- 改环境变量只 `restart` 不重建容器；卷属主不对非 root 写不进。
- 日志记密钥与完整参数；错误把堆栈原样返回调用方。
- 指标标签无界（路径/用户 id 入标签）；成本估算当账单对账。
- 本地构建命中缓存就以为没问题；干净环境冷构建才算数。

## 验收（含原 WEEK11 任务与验收要点）

原任务：①瘦身非 root 的 `Dockerfile` 与敏感文件忽略策略；②只绑本地的 Compose、命名 SQLite 卷与加固运行时；③部署文件校验与 HTTP 冒烟探针；④确定性测试覆盖部署安全不变量与冒烟行为；⑤记录部署、持久化、验证、安全边界与无 Docker 守护进程的限制。项目记录见 [WEEK11](../../../weekly/WEEK11.md)。

自测验收：

- [ ] 镜像可由项目元数据复现构建、非 root 运行，凭据不进镜像与 Compose；
- [ ] SQLite 在命名卷 `/data`，容器重启/重建后数据保留；
- [ ] 镜像与 Compose 都定义健康检查，冒烟走通真实任务并核对结果；
- [ ] 发布端口只绑 `127.0.0.1`，公网缺口（鉴权/TLS/限流）明写为限制；
- [ ] 日志为结构化 JSON、带 request_id、敏感字段脱敏；错误统一信封；
- [ ] 在装有 Docker 的机器上实际验证构建与重启（未验则诚实标注）；
- [ ] 示例断言全过。
