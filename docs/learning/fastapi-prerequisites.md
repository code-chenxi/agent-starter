# FastAPI 从零完整学习清单

假设完全不懂 FastAPI，从头列全。官方文档离线版在 `fastapi-official-guides/`，每节对应一个 HTML 文件。标记：⭐ 12 周计划必学 / ✅ 已学过 / 其余按需。

## 阶段 0：前置基础（学 FastAPI 之前）

- [ ] 0.1 Python 基础语法与函数
- [ ] 0.2 Python 类型注解（str | None、list、dict、泛型）
- [ ] 0.3 Python 类与对象、继承
- [ ] 0.4 Python 装饰器原理
- [ ] 0.5 Python 异常处理
- [ ] 0.6 Python 上下文管理器 with
- [ ] 0.7 Python 生成器与迭代器
- [ ] 0.8 Python async/await 与事件循环
- [ ] 0.9 Python 模块与包、导入机制
- [ ] 0.10 虚拟环境与包管理（venv/uv、pyproject.toml）
- [ ] 0.11 HTTP 协议：请求/响应、方法、状态码
- [ ] 0.12 JSON 数据格式
- [ ] 0.13 REST 接口设计概念
- [ ] 0.14 Pydantic 基础：BaseModel 与校验
- [ ] 0.15 命令行与 Git 基础

## 阶段 1：官方教程（tutorial，共 51 节，按序学）

- [ ] 00-async 异步入门 async/await ⭐（`fastapi-official-guides/tutorial/00-async.html`）
- [ ] 00-tutorial 教程总览（`fastapi-official-guides/tutorial/00-tutorial.html`）
- [ ] 01-first-steps 第一步：创建应用与第一个接口 ⭐ ✅（`fastapi-official-guides/tutorial/01-first-steps.html`）
- [ ] 02-path-params 路径参数 ⭐ ✅（`fastapi-official-guides/tutorial/02-path-params.html`）
- [ ] 03-query-params 查询参数 ⭐（`fastapi-official-guides/tutorial/03-query-params.html`）
- [ ] 04-body 请求体 ⭐ ✅（`fastapi-official-guides/tutorial/04-body.html`）
- [ ] 05-query-params-str-validations 查询参数字符串校验 ⭐（`fastapi-official-guides/tutorial/05-query-params-str-validations.html`）
- [ ] 06-path-params-numeric-validations 路径参数数值校验 ⭐（`fastapi-official-guides/tutorial/06-path-params-numeric-validations.html`）
- [ ] 07-query-param-models 查询参数模型（`fastapi-official-guides/tutorial/07-query-param-models.html`）
- [ ] 08-body-multiple-params 请求体多参数（`fastapi-official-guides/tutorial/08-body-multiple-params.html`）
- [ ] 09-body-fields 请求体字段 Field ⭐（`fastapi-official-guides/tutorial/09-body-fields.html`）
- [ ] 10-body-nested-models 嵌套模型 ⭐（`fastapi-official-guides/tutorial/10-body-nested-models.html`）
- [ ] 11-schema-extra-example Schema 示例数据（`fastapi-official-guides/tutorial/11-schema-extra-example.html`）
- [ ] 12-extra-data-types 额外数据类型（`fastapi-official-guides/tutorial/12-extra-data-types.html`）
- [ ] 13-cookie-params Cookie 参数（`fastapi-official-guides/tutorial/13-cookie-params.html`）
- [ ] 14-header-params 请求头参数（`fastapi-official-guides/tutorial/14-header-params.html`）
- [ ] 15-cookie-param-models Cookie 参数模型（`fastapi-official-guides/tutorial/15-cookie-param-models.html`）
- [ ] 16-header-param-models 请求头参数模型（`fastapi-official-guides/tutorial/16-header-param-models.html`）
- [ ] 17-response-model 响应模型 ⭐（`fastapi-official-guides/tutorial/17-response-model.html`）
- [ ] 18-extra-models 额外模型 ⭐（`fastapi-official-guides/tutorial/18-extra-models.html`）
- [ ] 19-response-status-code 响应状态码 ⭐ ✅（`fastapi-official-guides/tutorial/19-response-status-code.html`）
- [ ] 20-request-forms 表单请求（`fastapi-official-guides/tutorial/20-request-forms.html`）
- [ ] 21-request-form-models 表单模型（`fastapi-official-guides/tutorial/21-request-form-models.html`）
- [ ] 22-request-files 文件上传（`fastapi-official-guides/tutorial/22-request-files.html`）
- [ ] 23-request-forms-and-files 表单与文件（`fastapi-official-guides/tutorial/23-request-forms-and-files.html`）
- [ ] 24-handling-errors 错误处理 ⭐ ✅（`fastapi-official-guides/tutorial/24-handling-errors.html`）
- [ ] 25-path-operation-configuration 路径操作配置（`fastapi-official-guides/tutorial/25-path-operation-configuration.html`）
- [ ] 26-encoder JSON 编码器 jsonable_encoder（`fastapi-official-guides/tutorial/26-encoder.html`）
- [ ] 27-body-updates 请求体更新 PUT/PATCH（`fastapi-official-guides/tutorial/27-body-updates.html`）
- [ ] 28-dependencies 依赖注入入门 ⭐（`fastapi-official-guides/tutorial/28-dependencies.html`）
- [ ] 29-dependencies-classes-as-dependencies 类作为依赖（`fastapi-official-guides/tutorial/29-dependencies-classes-as-dependencies.html`）
- [ ] 30-dependencies-sub-dependencies 子依赖 ⭐（`fastapi-official-guides/tutorial/30-dependencies-sub-dependencies.html`）
- [ ] 31-dependencies-dependencies-in-path-operation-decorators 装饰器中的依赖（`fastapi-official-guides/tutorial/31-dependencies-dependencies-in-path-operation-decorators.html`）
- [ ] 32-dependencies-global-dependencies 全局依赖（`fastapi-official-guides/tutorial/32-dependencies-global-dependencies.html`）
- [ ] 33-dependencies-dependencies-with-yield yield 依赖（资源释放） ⭐（`fastapi-official-guides/tutorial/33-dependencies-dependencies-with-yield.html`）
- [ ] 34-security 安全总览（`fastapi-official-guides/tutorial/34-security.html`）
- [ ] 35-security-first-steps 安全第一步 OAuth2 密码模式（`fastapi-official-guides/tutorial/35-security-first-steps.html`）
- [ ] 36-security-get-current-user 获取当前用户（`fastapi-official-guides/tutorial/36-security-get-current-user.html`）
- [ ] 37-security-simple-oauth2 简单 OAuth2（`fastapi-official-guides/tutorial/37-security-simple-oauth2.html`）
- [ ] 38-security-oauth2-jwt OAuth2 与 JWT（`fastapi-official-guides/tutorial/38-security-oauth2-jwt.html`）
- [ ] 39-middleware 中间件（`fastapi-official-guides/tutorial/39-middleware.html`）
- [ ] 40-cors 跨域 CORS（`fastapi-official-guides/tutorial/40-cors.html`）
- [ ] 41-sql-databases SQL 数据库 ⭐（`fastapi-official-guides/tutorial/41-sql-databases.html`）
- [ ] 42-bigger-applications 大型应用拆分 APIRouter ⭐（`fastapi-official-guides/tutorial/42-bigger-applications.html`）
- [ ] 43-stream-json-lines 流式 JSON Lines ⭐（`fastapi-official-guides/tutorial/43-stream-json-lines.html`）
- [ ] 44-server-sent-events 服务器推送事件 SSE ⭐（`fastapi-official-guides/tutorial/44-server-sent-events.html`）
- [ ] 45-background-tasks 后台任务（`fastapi-official-guides/tutorial/45-background-tasks.html`）
- [ ] 46-metadata 元数据与文档地址（`fastapi-official-guides/tutorial/46-metadata.html`）
- [ ] 47-frontend 前端集成（`fastapi-official-guides/tutorial/47-frontend.html`）
- [ ] 48-static-files 静态文件（`fastapi-official-guides/tutorial/48-static-files.html`）
- [ ] 49-testing 测试 TestClient ⭐ ✅（`fastapi-official-guides/tutorial/49-testing.html`）
- [ ] 50-debugging 调试（`fastapi-official-guides/tutorial/50-debugging.html`）

## 阶段 2：进阶主题（advanced，共 39 节）

- [ ] 00-advanced 进阶总览（`fastapi-official-guides/advanced/00-advanced.html`）
- [ ] 01-stream-data 流式数据 ⭐（`fastapi-official-guides/advanced/01-stream-data.html`）
- [ ] 02-path-operation-advanced-configuration 路径操作高级配置（`fastapi-official-guides/advanced/02-path-operation-advanced-configuration.html`）
- [ ] 03-additional-status-codes 额外状态码（`fastapi-official-guides/advanced/03-additional-status-codes.html`）
- [ ] 04-response-directly 直接返回响应（`fastapi-official-guides/advanced/04-response-directly.html`）
- [ ] 05-custom-response 自定义响应（`fastapi-official-guides/advanced/05-custom-response.html`）
- [ ] 06-additional-responses 额外响应定义（`fastapi-official-guides/advanced/06-additional-responses.html`）
- [ ] 07-response-cookies 响应 Cookie（`fastapi-official-guides/advanced/07-response-cookies.html`）
- [ ] 08-response-headers 响应头（`fastapi-official-guides/advanced/08-response-headers.html`）
- [ ] 09-response-change-status-code 修改响应状态码（`fastapi-official-guides/advanced/09-response-change-status-code.html`）
- [ ] 10-advanced-dependencies 高级依赖（`fastapi-official-guides/advanced/10-advanced-dependencies.html`）
- [ ] 11-security 安全进阶（`fastapi-official-guides/advanced/11-security.html`）
- [ ] 12-security-oauth2-scopes OAuth2 作用域（`fastapi-official-guides/advanced/12-security-oauth2-scopes.html`）
- [ ] 13-security-http-basic-auth HTTP 基本认证（`fastapi-official-guides/advanced/13-security-http-basic-auth.html`）
- [ ] 14-using-request-directly 直接使用 Request 对象（`fastapi-official-guides/advanced/14-using-request-directly.html`）
- [ ] 15-dataclasses dataclass 支持（`fastapi-official-guides/advanced/15-dataclasses.html`）
- [ ] 16-middleware 中间件进阶（`fastapi-official-guides/advanced/16-middleware.html`）
- [ ] 17-sub-applications 子应用挂载（`fastapi-official-guides/advanced/17-sub-applications.html`）
- [ ] 18-behind-a-proxy 反向代理之后（`fastapi-official-guides/advanced/18-behind-a-proxy.html`）
- [ ] 19-templates 模板引擎（`fastapi-official-guides/advanced/19-templates.html`）
- [ ] 20-websockets WebSockets（`fastapi-official-guides/advanced/20-websockets.html`）
- [ ] 21-lifespan 生命周期事件 lifespan ⭐（`fastapi-official-guides/advanced/21-lifespan.html`）
- [ ] 22-opentelemetry OpenTelemetry 可观测性（`fastapi-official-guides/advanced/22-opentelemetry.html`）
- [ ] 23-testing-websockets 测试 WebSockets（`fastapi-official-guides/advanced/23-testing-websockets.html`）
- [ ] 24-testing-lifespan 测试 lifespan（`fastapi-official-guides/advanced/24-testing-lifespan.html`）
- [ ] 25-testing-dependencies 测试依赖覆盖 ⭐（`fastapi-official-guides/advanced/25-testing-dependencies.html`）
- [ ] 26-async-tests 异步测试 ⭐（`fastapi-official-guides/advanced/26-async-tests.html`）
- [ ] 27-settings 配置与环境变量 ⭐（`fastapi-official-guides/advanced/27-settings.html`）
- [ ] 28-openapi-callbacks OpenAPI 回调（`fastapi-official-guides/advanced/28-openapi-callbacks.html`）
- [ ] 29-openapi-webhooks OpenAPI Webhooks（`fastapi-official-guides/advanced/29-openapi-webhooks.html`）
- [ ] 30-wsgi WSGI 兼容（`fastapi-official-guides/advanced/30-wsgi.html`）
- [ ] 31-generate-clients 生成客户端（`fastapi-official-guides/advanced/31-generate-clients.html`）
- [ ] 32-advanced-python-types 高级 Python 类型（`fastapi-official-guides/advanced/32-advanced-python-types.html`）
- [ ] 33-json-base64-bytes JSON 中的 base64 字节（`fastapi-official-guides/advanced/33-json-base64-bytes.html`）
- [ ] 34-strict-content-type 严格 Content-Type（`fastapi-official-guides/advanced/34-strict-content-type.html`）
- [ ] 35-request-body-limits 请求体大小限制（`fastapi-official-guides/advanced/35-request-body-limits.html`）
- [ ] 36-fastapi-cli FastAPI CLI（`fastapi-official-guides/advanced/36-fastapi-cli.html`）
- [ ] 37-editor-support 编辑器支持（`fastapi-official-guides/advanced/37-editor-support.html`）
- [ ] 38-ai-development AI 辅助开发（`fastapi-official-guides/advanced/38-ai-development.html`）

## 阶段 3：部署（deployment，共 9 节）

- [ ] 00-index 部署总览（`fastapi-official-guides/deployment/00-index.html`）
- [ ] 01-versions 版本管理（`fastapi-official-guides/deployment/01-versions.html`）
- [ ] 02-fastapicloud FastAPI Cloud（`fastapi-official-guides/deployment/02-fastapicloud.html`）
- [ ] 03-https HTTPS（`fastapi-official-guides/deployment/03-https.html`）
- [ ] 04-manually 手动部署（`fastapi-official-guides/deployment/04-manually.html`）
- [ ] 05-concepts 部署概念（`fastapi-official-guides/deployment/05-concepts.html`）
- [ ] 06-cloud 云部署（`fastapi-official-guides/deployment/06-cloud.html`）
- [ ] 07-server-workers 服务器与 Worker（`fastapi-official-guides/deployment/07-server-workers.html`）
- [ ] 08-docker Docker 部署（`fastapi-official-guides/deployment/08-docker.html`）

## 阶段 4：配套知识（贯穿 12 周）

- [ ] pytest：发现、断言、fixture、monkeypatch、异步测试
- [ ] httpx：同步/异步客户端、超时、连接池
- [ ] SQLite 与 SQL 基础
- [ ] 日志 logging
- [ ] Docker 基础
- [ ] LLM 接口：Chat Completions、Tool Calling、结构化输出、Token 与上下文
- [ ] Agent Loop 与工具注册
- [ ] 评估方法：用例集与通过率

## 学法

按阶段顺序推进；⭐ 项优先且必须动手落进本仓库项目，其余先理解概念、用到再深挖。每节学完在清单打勾，笔记追加进 `docs/learning/`。

