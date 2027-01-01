# 阶段 2 项目实战：学习计划

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。

阶段 1 已经把 FastAPI 的概念学完了（路由、参数、依赖、安全、数据库、测试、后台任务、部署），所以**阶段 2 不再讲概念，只做任务**：十二篇全是任务单，在仓库根 `app/` 自己的项目上动手——梳理结构、加表、加 JWT、补测试、加缓存与后台任务、Docker 部署。每篇的结构固定：目标 → 动手任务（分步骤、可执行）→ 回链原文 → 代码示例（任务参考）→ 验收标准 → 常见坑。卡住时顺回链回阶段 1 原文查，不在这里重复学一遍。

配套代码在仓库根 `app-lab/`，每节一个目录、入口 `main.py`，与任务单同编号对应；示例全部纯标准库可运行（`python app-lab/<节>/main.py`），用 sqlite3、hmac/hashlib、dict+TTL 等等价演示 SQLAlchemy、PyJWT、Redis 的核心形状，动手前先跑一遍作参考。真正的交付物是 `app/` 项目本身的变化和 `tests/` 里新增的用例，不是读后感。

## 顺序与学法

按编号推进，不要跳：结构梳理是地基，加表与加 JWT 决定数据与边界，补测试保证改动可信，缓存与后台任务处理性能与慢活，Docker 部署负责上线。每篇的学法固定四步：

1. 跑配套示例，确认断言全过，把它当任务的参考形状；
2. 按动手任务的步骤在 `app/` 上做，卡住就顺「回链原文」回看对应章节；
3. 补上该篇要求的测试，跑全量 `pytest -q` 确认没弄坏别的；
4. 按验收标准逐条自测，能演示、能指出证据才算过关，再去工作台打勾。

| 节 | 在自己项目上做的事 | 配套参考 | 主要落点 |
|---|---|---|---|
| [01 项目结构与配置管理](01-project-structure.md) | 梳理分层与依赖方向、配置归口、加一个新配置字段 | `app-lab/01-project-structure/main.py` | `app/main.py`、`app/core/config.py` |
| [02 数据库与 ORM](02-database-orm.md) | 加一张带外键的表：迁移、repository、接口、测试 | `app-lab/02-database-orm/main.py` | `app/persistence/repository.py` |
| [03 认证与权限（JWT）](03-auth-jwt.md) | 从单 Token 演进到多用户 JWT：用户表、登录、验签、角色 | `app-lab/03-auth-jwt/main.py` | `app/core/auth.py` |
| [04 接口测试](04-testing.md) | 盘点覆盖缺口、先红后绿修问题、坏输入参数化 | `app-lab/04-testing/main.py` | `tests/` |
| [05 缓存与后台任务](05-cache-tasks.md) | 给读接口加 cache-aside、把慢活移出请求路径 | `app-lab/05-cache-tasks/main.py` | `app/rag/service.py`、`app/api/streaming.py` |
| [06 日志、错误处理与部署](06-logging-deploy.md) | Docker 冷构建、Compose 启动、冒烟、重启不丢数据、CI 门禁与回滚 | `app-lab/06-logging-deploy/main.py` | `Dockerfile`、`compose.yaml`、`app/observability/` |
| [07 数据库迁移 Alembic](07-alembic-migrations.md) | 版本化迁移链、upgrade/downgrade、数据迁移与回滚演练 | `app-lab/07-alembic-migrations/main.py` | `app/persistence/`、迁移目录 |
| [08 分页、筛选与排序](08-pagination-filtering.md) | 游标分页防跳页、筛选白名单、稳定排序 | `app-lab/08-pagination-filtering/main.py` | `app/api/`、`app/persistence/repository.py` |
| [09 文件上传与对象存储](09-file-upload-storage.md) | 分片校验、哈希去重、预签名直传、类型与大小限制 | `app-lab/09-file-upload-storage/main.py` | `app/api/`、存储层 |
| [10 WebSocket 实时推送](10-websocket.md) | 连接管理、广播、心跳、断线清理与鉴权 | `app-lab/10-websocket/main.py` | `app/api/` |
| [11 限流与幂等](11-rate-limit-idempotency.md) | 令牌桶限流、幂等键防重复提交 | `app-lab/11-rate-limit-idempotency/main.py` | `app/core/`、中间件 |
| [12 接口版本与错误码规范](12-api-versioning-errors.md) | 版本策略、错误信封、错误码字典 | `app-lab/12-api-versioning-errors/main.py` | `app/api/`、`app/core/` |

做完这一阶段，`app/` 就是一个结构清楚、数据与权限齐全、有测试守着、能部署上线的真实应用；再进 [阶段 3 Agent 开发](../agent/README.md)，那时模型与工具只是这个应用里多出来的一层业务。

## 与项目推进的关系

本阶段任务单对应项目推进中应用侧的实际工作：第 04 节对应修复 starter 并建立 pytest 基础，第 06 节对应 Docker 部署。其余主题（模型、循环、流式、持久化、工具审批、RAG、MCP、LangGraph、可靠性评估）归入阶段 3。做任务时以本文档顺序为准。

## 前置

- 阶段 0 Python 与阶段 1 FastAPI 全部学完——本阶段每篇的回链都指向阶段 1 原文，没学过的先回去学；
- 能在本地跑起 `app/` 与 `pytest`；第 06 节需要一台有 Docker 的机器，没有则按任务单诚实标注未验项。
