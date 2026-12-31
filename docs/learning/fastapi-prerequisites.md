# FastAPI 从零完整学习清单

假设完全不懂 FastAPI，从头列全。查证以官方网页 https://fastapi.tiangolo.com 为准；仓库内 `reference/fastapi-official-guides/` 只是离线备份，不作依据。标记：⭐ 必学 / ✅ 已学过 / 其余按需。

## 阶段 0 Python 学习

按 Python 官方教程 3.15 中文版 16 章学（https://docs.python.org/zh-cn/3.15/tutorial/），顺序与验收见[阶段 0 学习计划](stages/stage0/README.md)。

- [ ] 01-appetizer 1. 课前甜点
- [ ] 02-interpreter 2. 使用 Python 的解释器
- [ ] 03-introduction 3. Python 速览 ⭐
- [ ] 04-controlflow 4. 更多控制流工具 ⭐
- [ ] 05-datastructures 5. 数据结构 ⭐
- [ ] 06-modules 6. 模块 ⭐
- [ ] 07-inputoutput 7. 输入与输出
- [ ] 08-errors 8. 错误和异常 ⭐
- [ ] 09-classes 9. 类 ⭐
- [ ] 10-stdlib 10. 标准库概览
- [ ] 11-stdlib2 11. 标准库概览 --- 第二部分
- [ ] 12-venv 12. 虚拟环境和包
- [ ] 13-whatnow 13. 接下来？
- [ ] 14-interactive 14. 交互式编辑和编辑历史
- [ ] 15-floatingpoint 15. 浮点算术：问题和限制
- [ ] 16-appendix 16. 附录

## 阶段 1 FastAPI 学习

### Python 类型提示简介与并发


- [ ] 00-features FastAPI 特性（https://fastapi.tiangolo.com/features/）
- [ ] 00-python-types Python 类型提示简介 ⭐（https://fastapi.tiangolo.com/python-types/）
- [ ] 00-async 并发 async / await ⭐（https://fastapi.tiangolo.com/async/）
### 教程-用户指南

- [ ] 00-tutorial 教程-用户指南（https://fastapi.tiangolo.com/tutorial/tutorial/）
- [ ] 01-first-steps 第一步：创建应用与第一个接口 ⭐ ✅（https://fastapi.tiangolo.com/tutorial/first-steps/）
- [ ] 02-path-params 路径参数 ⭐ ✅（https://fastapi.tiangolo.com/tutorial/path-params/）
- [ ] 03-query-params 查询参数 ⭐（https://fastapi.tiangolo.com/tutorial/query-params/）
- [ ] 04-body 请求体 ⭐ ✅（https://fastapi.tiangolo.com/tutorial/body/）
- [ ] 05-query-params-str-validations 查询参数字符串校验 ⭐（https://fastapi.tiangolo.com/tutorial/query-params-str-validations/）
- [ ] 06-path-params-numeric-validations 路径参数数值校验 ⭐（https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/）
- [ ] 07-query-param-models 查询参数模型（https://fastapi.tiangolo.com/tutorial/query-param-models/）
- [ ] 08-body-multiple-params 请求体多参数（https://fastapi.tiangolo.com/tutorial/body-multiple-params/）
- [ ] 09-body-fields 请求体字段 Field ⭐（https://fastapi.tiangolo.com/tutorial/body-fields/）
- [ ] 10-body-nested-models 嵌套模型 ⭐（https://fastapi.tiangolo.com/tutorial/body-nested-models/）
- [ ] 11-schema-extra-example Schema 示例数据（https://fastapi.tiangolo.com/tutorial/schema-extra-example/）
- [ ] 12-extra-data-types 额外数据类型（https://fastapi.tiangolo.com/tutorial/extra-data-types/）
- [ ] 13-cookie-params Cookie 参数（https://fastapi.tiangolo.com/tutorial/cookie-params/）
- [ ] 14-header-params 请求头参数（https://fastapi.tiangolo.com/tutorial/header-params/）
- [ ] 15-cookie-param-models Cookie 参数模型（https://fastapi.tiangolo.com/tutorial/cookie-param-models/）
- [ ] 16-header-param-models 请求头参数模型（https://fastapi.tiangolo.com/tutorial/header-param-models/）
- [ ] 17-response-model 响应模型 ⭐（https://fastapi.tiangolo.com/tutorial/response-model/）
- [ ] 18-extra-models 额外模型 ⭐（https://fastapi.tiangolo.com/tutorial/extra-models/）
- [ ] 19-response-status-code 响应状态码 ⭐ ✅（https://fastapi.tiangolo.com/tutorial/response-status-code/）
- [ ] 20-request-forms 表单请求（https://fastapi.tiangolo.com/tutorial/request-forms/）
- [ ] 21-request-form-models 表单模型（https://fastapi.tiangolo.com/tutorial/request-form-models/）
- [ ] 22-request-files 文件上传（https://fastapi.tiangolo.com/tutorial/request-files/）
- [ ] 23-request-forms-and-files 表单与文件（https://fastapi.tiangolo.com/tutorial/request-forms-and-files/）
- [ ] 24-handling-errors 错误处理 ⭐ ✅（https://fastapi.tiangolo.com/tutorial/handling-errors/）
- [ ] 25-path-operation-configuration 路径操作配置（https://fastapi.tiangolo.com/tutorial/path-operation-configuration/）
- [ ] 26-encoder JSON 编码器 jsonable_encoder（https://fastapi.tiangolo.com/tutorial/encoder/）
- [ ] 27-body-updates 请求体更新 PUT/PATCH（https://fastapi.tiangolo.com/tutorial/body-updates/）
- [ ] 28-dependencies 依赖注入入门 ⭐（https://fastapi.tiangolo.com/tutorial/dependencies/）
- [ ] 29-dependencies-classes-as-dependencies 类作为依赖（https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/）
- [ ] 30-dependencies-sub-dependencies 子依赖 ⭐（https://fastapi.tiangolo.com/tutorial/dependencies-sub-dependencies/）
- [ ] 31-dependencies-dependencies-in-path-operation-decorators 装饰器中的依赖（https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-in-path-operation-decorators/）
- [ ] 32-dependencies-global-dependencies 全局依赖（https://fastapi.tiangolo.com/tutorial/dependencies-global-dependencies/）
- [ ] 33-dependencies-dependencies-with-yield yield 依赖（资源释放） ⭐（https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-with-yield/）
- [ ] 34-security 安全总览（https://fastapi.tiangolo.com/tutorial/security/）
- [ ] 35-security-first-steps 安全第一步 OAuth2 密码模式（https://fastapi.tiangolo.com/tutorial/security-first-steps/）
- [ ] 36-security-get-current-user 获取当前用户（https://fastapi.tiangolo.com/tutorial/security-get-current-user/）
- [ ] 37-security-simple-oauth2 简单 OAuth2（https://fastapi.tiangolo.com/tutorial/security-simple-oauth2/）
- [ ] 38-security-oauth2-jwt OAuth2 与 JWT（https://fastapi.tiangolo.com/tutorial/security-oauth2-jwt/）
- [ ] 39-middleware 中间件（https://fastapi.tiangolo.com/tutorial/middleware/）
- [ ] 40-cors 跨域 CORS（https://fastapi.tiangolo.com/tutorial/cors/）
- [ ] 41-sql-databases SQL 数据库 ⭐（https://fastapi.tiangolo.com/tutorial/sql-databases/）
- [ ] 42-bigger-applications 大型应用拆分 APIRouter ⭐（https://fastapi.tiangolo.com/tutorial/bigger-applications/）
- [ ] 43-stream-json-lines 流式 JSON Lines ⭐（https://fastapi.tiangolo.com/tutorial/stream-json-lines/）
- [ ] 44-server-sent-events 服务器推送事件 SSE ⭐（https://fastapi.tiangolo.com/tutorial/server-sent-events/）
- [ ] 45-background-tasks 后台任务（https://fastapi.tiangolo.com/tutorial/background-tasks/）
- [ ] 46-metadata 元数据与文档地址（https://fastapi.tiangolo.com/tutorial/metadata/）
- [ ] 47-frontend 前端集成（https://fastapi.tiangolo.com/tutorial/frontend/）
- [ ] 48-static-files 静态文件（https://fastapi.tiangolo.com/tutorial/static-files/）
- [ ] 49-testing 测试 TestClient ⭐ ✅（https://fastapi.tiangolo.com/tutorial/testing/）
- [ ] 50-debugging 调试（https://fastapi.tiangolo.com/tutorial/debugging/）

### 高级用户指南

- [ ] 00-advanced 进阶总览（https://fastapi.tiangolo.com/advanced/advanced/）
- [ ] 01-stream-data 流式数据 ⭐（https://fastapi.tiangolo.com/advanced/stream-data/）
- [ ] 02-path-operation-advanced-configuration 路径操作高级配置（https://fastapi.tiangolo.com/advanced/path-operation-advanced-configuration/）
- [ ] 03-additional-status-codes 额外状态码（https://fastapi.tiangolo.com/advanced/additional-status-codes/）
- [ ] 04-response-directly 直接返回响应（https://fastapi.tiangolo.com/advanced/response-directly/）
- [ ] 05-custom-response 自定义响应（https://fastapi.tiangolo.com/advanced/custom-response/）
- [ ] 06-additional-responses 额外响应定义（https://fastapi.tiangolo.com/advanced/additional-responses/）
- [ ] 07-response-cookies 响应 Cookie（https://fastapi.tiangolo.com/advanced/response-cookies/）
- [ ] 08-response-headers 响应头（https://fastapi.tiangolo.com/advanced/response-headers/）
- [ ] 09-response-change-status-code 修改响应状态码（https://fastapi.tiangolo.com/advanced/response-change-status-code/）
- [ ] 10-advanced-dependencies 高级依赖（https://fastapi.tiangolo.com/advanced/advanced-dependencies/）
- [ ] 11-security 安全进阶（https://fastapi.tiangolo.com/advanced/security/）
- [ ] 12-security-oauth2-scopes OAuth2 作用域（https://fastapi.tiangolo.com/advanced/security-oauth2-scopes/）
- [ ] 13-security-http-basic-auth HTTP 基本认证（https://fastapi.tiangolo.com/advanced/security-http-basic-auth/）
- [ ] 14-using-request-directly 直接使用 Request 对象（https://fastapi.tiangolo.com/advanced/using-request-directly/）
- [ ] 15-dataclasses dataclass 支持（https://fastapi.tiangolo.com/advanced/dataclasses/）
- [ ] 16-middleware 中间件进阶（https://fastapi.tiangolo.com/advanced/middleware/）
- [ ] 17-sub-applications 子应用挂载（https://fastapi.tiangolo.com/advanced/sub-applications/）
- [ ] 18-behind-a-proxy 反向代理之后（https://fastapi.tiangolo.com/advanced/behind-a-proxy/）
- [ ] 19-templates 模板引擎（https://fastapi.tiangolo.com/advanced/templates/）
- [ ] 20-websockets WebSockets（https://fastapi.tiangolo.com/advanced/websockets/）
- [ ] 21-lifespan 生命周期事件 lifespan ⭐（https://fastapi.tiangolo.com/advanced/lifespan/）
- [ ] 22-opentelemetry OpenTelemetry 可观测性（https://fastapi.tiangolo.com/advanced/opentelemetry/）
- [ ] 23-testing-websockets 测试 WebSockets（https://fastapi.tiangolo.com/advanced/testing-websockets/）
- [ ] 24-testing-lifespan 测试 lifespan（https://fastapi.tiangolo.com/advanced/testing-lifespan/）
- [ ] 25-testing-dependencies 测试依赖覆盖 ⭐（https://fastapi.tiangolo.com/advanced/testing-dependencies/）
- [ ] 26-async-tests 异步测试 ⭐（https://fastapi.tiangolo.com/advanced/async-tests/）
- [ ] 27-settings 配置与环境变量 ⭐（https://fastapi.tiangolo.com/advanced/settings/）
- [ ] 28-openapi-callbacks OpenAPI 回调（https://fastapi.tiangolo.com/advanced/openapi-callbacks/）
- [ ] 29-openapi-webhooks OpenAPI Webhooks（https://fastapi.tiangolo.com/advanced/openapi-webhooks/）
- [ ] 30-wsgi WSGI 兼容（https://fastapi.tiangolo.com/advanced/wsgi/）
- [ ] 31-generate-clients 生成客户端（https://fastapi.tiangolo.com/advanced/generate-clients/）
- [ ] 32-advanced-python-types 高级 Python 类型（https://fastapi.tiangolo.com/advanced/advanced-python-types/）
- [ ] 33-json-base64-bytes JSON 中的 base64 字节（https://fastapi.tiangolo.com/advanced/json-base64-bytes/）
- [ ] 34-strict-content-type 严格 Content-Type（https://fastapi.tiangolo.com/advanced/strict-content-type/）
- [ ] 35-request-body-limits 请求体大小限制（https://fastapi.tiangolo.com/advanced/request-body-limits/）
- [ ] 36-fastapi-cli FastAPI CLI（https://fastapi.tiangolo.com/advanced/fastapi-cli/）
- [ ] 37-editor-support 编辑器支持（https://fastapi.tiangolo.com/advanced/editor-support/）
- [ ] 38-ai-development 使用 AI 开发（https://fastapi.tiangolo.com/advanced/ai-development/）

### 部署

- [ ] 00-index 部署总览（https://fastapi.tiangolo.com/deployment/index/）
- [ ] 01-versions 版本管理（https://fastapi.tiangolo.com/deployment/versions/）
- [ ] 02-fastapicloud FastAPI Cloud（https://fastapi.tiangolo.com/deployment/fastapicloud/）
- [ ] 03-https HTTPS（https://fastapi.tiangolo.com/deployment/https/）
- [ ] 04-manually 手动部署（https://fastapi.tiangolo.com/deployment/manually/）
- [ ] 05-concepts 部署概念（https://fastapi.tiangolo.com/deployment/concepts/）
- [ ] 06-cloud 云部署（https://fastapi.tiangolo.com/deployment/cloud/）
- [ ] 07-server-workers 服务器与 Worker（https://fastapi.tiangolo.com/deployment/server-workers/）
- [ ] 08-docker Docker 部署（https://fastapi.tiangolo.com/deployment/docker/）

### 如何操作 - 诀窍

- [ ] 00-index 通用 - 如何操作 - 诀窍（https://fastapi.tiangolo.com/how-to/general/）
- [ ] 01-pydantic-v2-migration 从 Pydantic v1 迁移到 Pydantic v2（https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/）
- [ ] 02-graphql GraphQL（https://fastapi.tiangolo.com/how-to/graphql/）
- [ ] 03-custom-request-and-route 自定义 Request 和 APIRoute 类（https://fastapi.tiangolo.com/how-to/custom-request-and-route/）
- [ ] 04-conditional-openapi 按条件配置 OpenAPI（https://fastapi.tiangolo.com/how-to/conditional-openapi/）
- [ ] 05-extending-openapi 扩展 OpenAPI（https://fastapi.tiangolo.com/how-to/extending-openapi/）
- [ ] 06-separate-openapi-schemas 输入输出分别生成 Schema（https://fastapi.tiangolo.com/how-to/separate-openapi-schemas/）
- [ ] 07-custom-docs-ui-assets 自托管自定义文档 UI 静态资源（https://fastapi.tiangolo.com/how-to/custom-docs-ui-assets/）

## 阶段 2 项目实战

把 FastAPI 用进真实应用：项目结构、数据库、认证、测试、缓存任务与部署。文档在 `stages/app/`，代码在 `app-lab/`。

- [ ] 01-project-structure 项目结构与配置
- [ ] 02-database-orm 数据库与 ORM
- [ ] 03-auth-jwt 认证与 JWT
- [ ] 04-testing 测试与质量保障
- [ ] 05-cache-tasks 缓存与后台任务
- [ ] 06-logging-deploy 日志、部署与发布

## 阶段 3 Agent 开发

在应用之上构建 Agent：模型接口、工具循环、流式响应、持久化、RAG、MCP 与可靠性评估。文档在 `stages/agent/`，代码在 `agent-lab/`。

- [ ] 01-model-api 模型 API 与结构化输出
- [ ] 02-tool-loop 工具调用与 Agent Loop
- [ ] 03-streaming-sse 流式响应 SSE
- [ ] 04-persistence 会话持久化
- [ ] 05-rag RAG 检索增强
- [ ] 06-mcp MCP 工具协议
- [ ] 07-reliability-eval 可靠性与评估

## 阶段 4 前端开发

React + TypeScript 给 Agent 接口做前端，任务驱动。文档在 `stages/frontend/`，代码在 `react-lab/`。

- [ ] 01-environment-vite 环境与 Vite
- [ ] 02-components-state 组件与状态
- [ ] 03-api-client 调 FastAPI 接口
- [ ] 04-sse-chat-ui SSE 流式聊天界面
- [ ] 05-tool-call-ui 工具调用展示
- [ ] 06-deploy 部署

## 配套知识

### 配套

- [ ] pytest：发现、断言、fixture、monkeypatch、异步测试
- [ ] httpx：同步/异步客户端、超时、连接池
- [ ] SQLite 与 SQL 基础
- [ ] 日志 logging
- [ ] Docker 基础
- [ ] LLM 接口：Chat Completions、Tool Calling、结构化输出、Token 与上下文
- [ ] Agent Loop 与工具注册
- [ ] 评估方法：用例集与通过率

### 杂项

官方教程未覆盖、学 FastAPI 用得上的主题。

- [ ] 01-type-annotations 类型注解 ⭐
- [ ] 02-decorators 装饰器原理 ⭐
- [ ] 03-context-managers 上下文管理器 with
- [ ] 04-async async/await 与事件循环 ⭐
- [ ] 05-http HTTP 协议
- [ ] 06-rest REST 接口设计概念
- [ ] 07-pydantic Pydantic 基础 ⭐
- [ ] 08-cli-git CLI 与 Git

## 学法

按阶段顺序推进；⭐ 项优先且必须动手落进本仓库项目，其余先理解概念、用到再深挖。每节学完在清单打勾，笔记追加进 `docs/learning/`。

