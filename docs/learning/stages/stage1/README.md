# 阶段 1 FastAPI 学习：学习计划

阶段 1 全部内容都在这一份计划里，按下面顺序学：前置三篇 → 特性与基础概念 → 教程-用户指南 → 高级用户指南 → CLI / 编辑器 / AI 开发 → 部署 → 诀窍。勾选以自测过关为准、只在总清单 `../../fastapi-prerequisites.md` 打勾。查证以 FastAPI 官方网页 https://fastapi.tiangolo.com 为准，每篇注明对应官方链接；示例代码在仓库根 `ai-lab/`（tutorial / advanced / deploy / howto 四组与下面各组对应），每节一个目录、入口 `main.py`，与文档同编号对应。

## 0. 前置三篇（配套知识杂项，先读）

阶段 1 大量用到装饰器、Pydantic 模型与 async，正式开始前先补这三篇，读完再往下，遇到不懂的语法回查对应篇。

<details class="fold-list" open>
<summary>本组清单（3 项）</summary>

- [02 装饰器原理](../misc/02-decorators.md)：路由与依赖的 `@app.get`、`@field_validator` 从哪来。验收：能说清装饰器是「接收函数、返回新函数」，`@` 只是语法糖。
- [07 Pydantic 基础](../misc/07-pydantic.md)：请求/响应模型的校验机制。验收：能解释 `BaseModel` 为什么不用自己写校验代码。
- [04 async/await 与事件循环](../misc/04-async.md)：`async def` 路由与并发模型。验收：能区分同步/异步等待，知道协程对象要 `await` 才执行。

</details>

## 1. 特性与基础概念

先建立全局印象，再补两个贯穿全程的概念。

<details class="fold-list">
<summary>本组清单（3 项）</summary>

- [FastAPI 特性](00-features.md)：框架卖点总览，知道后面每块在解决什么。验收：能复述类型提示、依赖注入、自动文档三件事的关系。
- [Python 类型提示简介](00-python-types.md)：注解写给编辑器与 FastAPI 看。验收：能读懂 `str | None`、`list[...]` 并给函数补注解。
- [并发 async / await](00-async.md)：FastAPI 视角的并发模型。验收：能判断一个路由该用 `async def` 还是 `def`。

</details>

## 2. 教程-用户指南

主线。按编号推进：先请求进出（参数、请求体、响应），再依赖注入与安全，最后中间件、数据库、大型应用、流式、测试。示例在 `ai-lab/tutorial/`。

<details class="fold-list">
<summary>本组清单（51 项）</summary>

- [00-tutorial 教程-用户指南](00-tutorial.md)
- [01-first-steps 第一步：创建应用与第一个接口](01-first-steps.md)
- [02-path-params 路径参数](02-path-params.md)
- [03-query-params 查询参数](03-query-params.md)
- [04-body 请求体](04-body.md)
- [05-query-params-str-validations 查询参数字符串校验](05-query-params-str-validations.md)
- [06-path-params-numeric-validations 路径参数数值校验](06-path-params-numeric-validations.md)
- [07-query-param-models 查询参数模型](07-query-param-models.md)
- [08-body-multiple-params 请求体多参数](08-body-multiple-params.md)
- [09-body-fields 请求体字段 Field](09-body-fields.md)
- [10-body-nested-models 嵌套模型](10-body-nested-models.md)
- [11-schema-extra-example Schema 示例数据](11-schema-extra-example.md)
- [12-extra-data-types 额外数据类型](12-extra-data-types.md)
- [13-cookie-params Cookie 参数](13-cookie-params.md)
- [14-header-params 请求头参数](14-header-params.md)
- [15-cookie-param-models Cookie 参数模型](15-cookie-param-models.md)
- [16-header-param-models 请求头参数模型](16-header-param-models.md)
- [17-response-model 响应模型](17-response-model.md)
- [18-extra-models 额外模型](18-extra-models.md)
- [19-response-status-code 响应状态码](19-response-status-code.md)
- [20-request-forms 表单请求](20-request-forms.md)
- [21-request-form-models 表单模型](21-request-form-models.md)
- [22-request-files 文件上传](22-request-files.md)
- [23-request-forms-and-files 表单与文件](23-request-forms-and-files.md)
- [24-handling-errors 错误处理](24-handling-errors.md)
- [25-path-operation-configuration 路径操作配置](25-path-operation-configuration.md)
- [26-encoder JSON 编码器 jsonable_encoder](26-encoder.md)
- [27-body-updates 请求体更新 PUT/PATCH](27-body-updates.md)
- [28-dependencies 依赖注入入门](28-dependencies.md)
- [29-dependencies-classes-as-dependencies 类作为依赖](29-dependencies-classes-as-dependencies.md)
- [30-dependencies-sub-dependencies 子依赖](30-dependencies-sub-dependencies.md)
- [31-dependencies-dependencies-in-path-operation-decorators 装饰器中的依赖](31-dependencies-dependencies-in-path-operation-decorators.md)
- [32-dependencies-global-dependencies 全局依赖](32-dependencies-global-dependencies.md)
- [33-dependencies-dependencies-with-yield yield 依赖（资源释放）](33-dependencies-dependencies-with-yield.md)
- [34-security 安全总览](34-security.md)
- [35-security-first-steps 安全第一步 OAuth2 密码模式](35-security-first-steps.md)
- [36-security-get-current-user 获取当前用户](36-security-get-current-user.md)
- [37-security-simple-oauth2 简单 OAuth2](37-security-simple-oauth2.md)
- [38-security-oauth2-jwt OAuth2 与 JWT](38-security-oauth2-jwt.md)
- [39-middleware 中间件](39-middleware.md)
- [40-cors 跨域 CORS](40-cors.md)
- [41-sql-databases SQL 数据库](41-sql-databases.md)
- [42-bigger-applications 大型应用拆分 APIRouter](42-bigger-applications.md)
- [43-stream-json-lines 流式 JSON Lines](43-stream-json-lines.md)
- [44-server-sent-events 服务器推送事件 SSE](44-server-sent-events.md)
- [45-background-tasks 后台任务](45-background-tasks.md)
- [46-metadata 元数据与文档地址](46-metadata.md)
- [47-frontend 前端集成](47-frontend.md)
- [48-static-files 静态文件](48-static-files.md)
- [49-testing 测试 TestClient](49-testing.md)
- [50-debugging 调试](50-debugging.md)

</details>

验收：能从零写一个带校验、依赖注入、JWT 登录、测试的完整接口，并解释每个装饰器与参数声明的作用。

## 3. 高级用户指南

教程的深化：响应细节、高级依赖与安全、WebSockets、lifespan、测试进阶、配置、OpenAPI 进阶。示例在 `ai-lab/advanced/`，按编号推进，⭐ 项深学。

<details class="fold-list">
<summary>本组清单（39 项）</summary>

- [00-advanced 进阶总览](../stage2/00-advanced.md)
- [01-stream-data 流式数据](../stage2/01-stream-data.md)
- [02-path-operation-advanced-configuration 路径操作高级配置](../stage2/02-path-operation-advanced-configuration.md)
- [03-additional-status-codes 额外状态码](../stage2/03-additional-status-codes.md)
- [04-response-directly 直接返回响应](../stage2/04-response-directly.md)
- [05-custom-response 自定义响应](../stage2/05-custom-response.md)
- [06-additional-responses 额外响应定义](../stage2/06-additional-responses.md)
- [07-response-cookies 响应 Cookie](../stage2/07-response-cookies.md)
- [08-response-headers 响应头](../stage2/08-response-headers.md)
- [09-response-change-status-code 修改响应状态码](../stage2/09-response-change-status-code.md)
- [10-advanced-dependencies 高级依赖](../stage2/10-advanced-dependencies.md)
- [11-security 安全进阶](../stage2/11-security.md)
- [12-security-oauth2-scopes OAuth2 作用域](../stage2/12-security-oauth2-scopes.md)
- [13-security-http-basic-auth HTTP 基本认证](../stage2/13-security-http-basic-auth.md)
- [14-using-request-directly 直接使用 Request 对象](../stage2/14-using-request-directly.md)
- [15-dataclasses dataclass 支持](../stage2/15-dataclasses.md)
- [16-middleware 中间件进阶](../stage2/16-middleware.md)
- [17-sub-applications 子应用挂载](../stage2/17-sub-applications.md)
- [18-behind-a-proxy 反向代理之后](../stage2/18-behind-a-proxy.md)
- [19-templates 模板引擎](../stage2/19-templates.md)
- [20-websockets WebSockets](../stage2/20-websockets.md)
- [21-lifespan 生命周期事件 lifespan](../stage2/21-lifespan.md)
- [22-opentelemetry OpenTelemetry 可观测性](../stage2/22-opentelemetry.md)
- [23-testing-websockets 测试 WebSockets](../stage2/23-testing-websockets.md)
- [24-testing-lifespan 测试 lifespan](../stage2/24-testing-lifespan.md)
- [25-testing-dependencies 测试依赖覆盖](../stage2/25-testing-dependencies.md)
- [26-async-tests 异步测试](../stage2/26-async-tests.md)
- [27-settings 配置与环境变量](../stage2/27-settings.md)
- [28-openapi-callbacks OpenAPI 回调](../stage2/28-openapi-callbacks.md)
- [29-openapi-webhooks OpenAPI Webhooks](../stage2/29-openapi-webhooks.md)
- [30-wsgi WSGI 兼容](../stage2/30-wsgi.md)
- [31-generate-clients 生成客户端](../stage2/31-generate-clients.md)
- [32-advanced-python-types 高级 Python 类型](../stage2/32-advanced-python-types.md)
- [33-json-base64-bytes JSON 中的 base64 字节](../stage2/33-json-base64-bytes.md)
- [34-strict-content-type 严格 Content-Type](../stage2/34-strict-content-type.md)
- [35-request-body-limits 请求体大小限制](../stage2/35-request-body-limits.md)
- [36-fastapi-cli FastAPI CLI](../stage2/36-fastapi-cli.md)
- [37-editor-support 编辑器支持](../stage2/37-editor-support.md)
- [38-ai-development 使用 AI 开发](../stage2/38-ai-development.md)

</details>

验收：能处理自定义响应、作用域权限、WebSocket 与生命周期，并给依赖写覆盖测试。

## 4. CLI、编辑器支持、使用 AI 开发

工具链三篇，学完高级指南顺手过一遍，日常开发天天用。

<details class="fold-list">
<summary>本组清单（3 项）</summary>

- [FastAPI CLI](../stage2/36-fastapi-cli.md)：`fastapi dev/run` 与 uvicorn 的关系。验收：能用 CLI 起服务并说清入口约定。
- [编辑器支持](../stage2/37-editor-support.md)：类型检查与补全配置。验收：编辑器里能跳定义、报类型错。
- [使用 AI 开发](../stage2/38-ai-development.md)：官方 skill 与 AI 协作方式。验收：知道 skill 随版本更新、怎么启用。

</details>

## 5. 部署

把应用送上线：版本、HTTPS、云与手动部署、Worker、Docker。示例在 `ai-lab/deploy/`。

<details class="fold-list">
<summary>本组清单（9 项）</summary>

- [部署总览](../stage3/00-index.md)
- [版本管理](../stage3/01-versions.md)
- [FastAPI Cloud](../stage3/02-fastapicloud.md)
- [HTTPS](../stage3/03-https.md)
- [手动部署](../stage3/04-manually.md)
- [部署概念](../stage3/05-concepts.md)
- [云部署](../stage3/06-cloud.md)
- [服务器与 Worker](../stage3/07-server-workers.md)
- [Docker 部署](../stage3/08-docker.md)

</details>

验收：能选一种方式部署并解释 HTTPS、Worker 数与容器各自解决什么。

## 6. 如何操作 - 诀窍

按需查的配方：Pydantic 迁移、GraphQL、自定义路由、OpenAPI 定制、文档 UI 自托管。示例在 `ai-lab/howto/`，不用顺序学完，遇到对应问题回来查。

<details class="fold-list">
<summary>本组清单（8 项）</summary>

- [通用 - 如何操作 - 诀窍](../howto/00-index.md)
- [从 Pydantic v1 迁移到 Pydantic v2](../howto/01-pydantic-v2-migration.md)
- [GraphQL](../howto/02-graphql.md)
- [自定义 Request 和 APIRoute 类](../howto/03-custom-request-and-route.md)
- [按条件配置 OpenAPI](../howto/04-conditional-openapi.md)
- [扩展 OpenAPI](../howto/05-extending-openapi.md)
- [是否为输入和输出分别生成 OpenAPI JSON Schema](../howto/06-separate-openapi-schemas.md)
- [自托管自定义文档 UI 静态资源](../howto/07-custom-docs-ui-assets.md)

</details>

验收：能判断自己的问题属于哪篇诀窍并照着改出来。
