# 阶段 2 应用开发 · 学习计划

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)。阶段 1 学的是 FastAPI 框架本身（路由、参数、依赖、安全、测试的入门形态）；阶段 2 把这些拼成一个能长期维护的真实应用：结构怎么分、配置怎么管、数据怎么存、谁能访问、怎么测、怎么缓存与异步、怎么上线。学完这一阶段，再进 [阶段 3 Agent 开发](../agent/README.md)，那时模型与工具只是这个应用里多出来的一层业务。

配套代码在仓库根 `app-lab/`，每节一个目录、入口 `main.py`，与本文档同编号对应；示例全部纯标准库可运行（`python app-lab/<节>/main.py`），用 sqlite3、hmac/hashlib、dict+TTL 等等价演示 SQLAlchemy、PyJWT、Redis 的核心思想，并注明对应关系——先懂原理，再学库的 API。项目实际代码在 `app/`，每篇概念讲解都会指到真实文件与函数，读完示例就去读项目实现。

## 顺序与学法

按编号推进，不要跳：结构与配置是地基，数据库与认证决定数据与边界，测试保证改动可信，缓存与后台任务处理性能与慢活，日志与部署负责上线。每篇的学法固定四步：

1. 先跑配套示例，看断言覆盖了哪些行为；
2. 读概念讲解，对照打开项目里指到的真实文件；
3. 做动手练习（改示例或在项目里定位对应实现）；
4. 按验收清单自测，能演示、能指出证据才算过关，勾选只在总清单打勾。

| 节 | 主题 | 配套代码 | 项目落点 |
|---|---|---|---|
| [01 项目结构与配置管理](01-project-structure.md) | 分层、依赖方向、环境变量归口、启动校验 | `app-lab/01-project-structure/main.py` | `app/main.py` 的 `create_app()`、`app/core/config.py` 的 `Settings` |
| [02 数据库与 ORM](02-database-orm.md) | 表与外键、repository、事务、迁移（SQLAlchemy 对照） | `app-lab/02-database-orm/main.py` | `app/persistence/repository.py` 的 `SQLiteRepository` |
| [03 认证与权限（JWT）](03-auth-jwt.md) | 密码哈希、JWT 签发/验签、401 与 403、角色授权 | `app-lab/03-auth-jwt/main.py` | `app/core/auth.py` 的单 Token 鉴权（现状与演进） |
| [04 接口测试](04-testing.md) | pytest 发现、TestClient、参数化坏输入、先红后绿 | `app-lab/04-testing/main.py` | `tests/test_app.py` 等；含原 WEEK1 修复 starter |
| [05 缓存与后台任务](05-cache-tasks.md) | TTL、cache-aside、写后失效、队列与工作线程 | `app-lab/05-cache-tasks/main.py` | `app/rag/service.py` 索引缓存、`app/api/streaming.py` 队列 |
| [06 日志、错误处理与部署](06-logging-deploy.md) | 结构化日志、错误信封、Docker/Compose、健康检查 | `app-lab/06-logging-deploy/main.py` | `app/observability/`、`app/core/errors.py`、`Dockerfile`；含原 WEEK11 |

## 与原 12 周记录的关系

原 `docs/weekly/WEEK*.md` 是项目推进记录（做了什么、何时验收），不删除；本阶段把其中属于应用开发的内容拆成学习文档：第 04 节含 [WEEK1 修复 starter](../../../weekly/WEEK1.md)，第 06 节含 [WEEK11 Docker 部署](../../../weekly/WEEK11.md)。其余周次（模型、循环、流式、持久化、工具审批、RAG、MCP、LangGraph、可靠性评估）归入阶段 3。学习时以本文档顺序为准，周记作项目记录回链查证。

## 前置

- 阶段 0 Python 与阶段 1 FastAPI 的核心节（路由、请求体、依赖、错误处理、测试入门）；
- 附录杂项里与本阶段强相关的三篇已在阶段 1 开头标注：装饰器、Pydantic、async（见 [阶段 1 学习计划](../stage1/README.md) 开头的前置说明）。
