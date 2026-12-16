# FastAPI 前置知识清单

已掌握（第 1 周）：应用对象与路由装饰器、请求体 Pydantic 校验、422 错误处理、TestClient、uvicorn 与 FastAPI 分工、Spring 对照。官方教程 First Steps、Path Parameters 已实操。

## 立即必学（第 2 周接真实模型前）

| 主题 | 为什么 | 官方文档 |
|---|---|---|
| async/await 基础 | 模型 API 调用是网络 IO，同步阻塞会拖住整个服务；第 2 周起路由与客户端都要异步 | `tutorial/00-async.html`，已有笔记 `windows-fastapi-setup/07-Python异步编程详解.md` |
| 请求体与响应模型 | Agent 接口的入参出参要定型，response_model 控制返回字段 | `tutorial/04-body.html`、`17-response-model.html`、`18-extra-models.html` |
| 依赖注入 Depends | ModelClient、配置、数据库会话都靠它注入，替代全局变量 | `tutorial/28-dependencies.html` 至 `33-dependencies-dependencies-with-yield.html` |
| 配置与环境变量 | API Key 放 .env，pydantic-settings 读取，第 2 周直接用 | `advanced/27-settings.html` |
| 错误处理进阶 | 模型超时、鉴权失败、坏输出的统一错误结构 | `tutorial/24-handling-errors.html`、`19-response-status-code.html` |
| 测试进阶 | 依赖覆盖（dependency_overrides）是 mock 模型切换的正规做法 | `tutorial/49-testing.html`、`advanced/25-testing-dependencies.html`、`26-async-tests.html` |

## 按周补（用到再学）

| 主题 | 用到的周 | 官方文档 |
|---|---|---|
| 流式响应与 SSE | 第 4 周 | `advanced/01-stream-data.html`、`tutorial/43-stream-json-lines.html`、`44-server-sent-events.html` |
| 生命周期 lifespan | 第 4–5 周 | `advanced/21-lifespan.html` |
| 大型应用拆分 APIRouter | 第 5 周起 | `tutorial/42-bigger-applications.html` |
| SQL 数据库 | 第 5 周 | `tutorial/41-sql-databases.html` |
| 中间件与 CORS | 第 10 周 | `tutorial/39-middleware.html`、`40-cors.html`、`advanced/16-middleware.html` |
| 后台任务 | 第 10 周 | `tutorial/45-background-tasks.html` |
| 安全与鉴权 | 需要时 | `tutorial/34-security.html` 起，`advanced/11-security.html` 起 |

## 暂缓

WebSockets、模板、静态文件、前端、WSGI、OpenAPI 回调/Webhooks、生成客户端、OAuth2 全套——12 周计划用不上或只沾边，遇到再查官方文档。

## 学法

每项先讲原理（对照本仓库代码与 Spring 类比），再在项目里落一小步，笔记追加进 `docs/learning/`。不刷完整本官方文档，只学计划用得上的。
