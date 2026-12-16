# 前置知识清单（12 周计划）

状态标记：✅ 已掌握 / 🔶 接触过需巩固 / ⬜ 待学。按层补，不刷整本官方文档。

## 一、Python 语言

| 主题 | 状态 | 用在哪 |
|---|---|---|
| 类型注解（str \| None、dict、泛型） | 🔶 | 全程，FastAPI/Pydantic 靠它驱动 |
| 装饰器原理 | 🔶 | 路由、pytest fixture |
| 异常处理与自定义异常 | 🔶 | 错误分层 |
| 上下文管理器 with | ⬜ | 文件、数据库会话、httpx 客户端 |
| 生成器与迭代器 | ⬜ | 流式输出（第 4 周） |
| async/await 与事件循环 | ⬜ | 第 2 周起全部 IO |
| 模块与包、相对导入 | 🔶 | 项目拆分（第 5 周） |
| dataclass 与 Pydantic 模型区别 | ⬜ | 数据建模选型 |
| 常见坑：bool 是 int 子类、浮点非有限、可变默认参数 | ✅ | 第 1 周已踩过 |

## 二、HTTP 与 Web 基础

| 主题 | 状态 | 用在哪 |
|---|---|---|
| 请求/响应结构、方法与状态码语义 | 🔶 | 接口设计、错误处理 |
| JSON 与 Content-Type | ✅ | 全程 |
| 路径/查询/请求体/请求头参数区别 | 🔶 | 接口设计 |
| REST 资源建模 | ⬜ | 第 5 周起多接口 |
| OpenAPI/Swagger 文档生成原理 | ⬜ | 接口自文档 |
| CORS、中间件概念 | ⬜ | 第 10 周 |
| SSE 与流式传输原理 | ⬜ | 第 4 周 |
| 超时、重试、连接池概念 | ⬜ | 第 2 周模型调用 |

## 三、FastAPI 本身

| 主题 | 状态 | 官方文档 |
|---|---|---|
| 应用对象、路由装饰器、uvicorn 分工 | ✅ | tutorial/01-first-steps |
| 请求体校验、422、field_validator | ✅ | tutorial/04-body |
| 响应模型 response_model、额外模型 | ⬜ | tutorial/17、18 |
| 依赖注入 Depends（含 yield 依赖） | ⬜ | tutorial/28–33 |
| 配置与环境变量 pydantic-settings | ⬜ | advanced/27-settings |
| 错误处理进阶、自定义异常处理器 | 🔶 | tutorial/24 |
| APIRouter 大型应用拆分 | ⬜ | tutorial/42 |
| 生命周期 lifespan | ⬜ | advanced/21 |
| 后台任务、中间件、CORS | ⬜ | tutorial/39、40、45 |
| 安全鉴权（API Key、OAuth2、JWT） | ⬜ | tutorial/34–38 |

## 四、Pydantic

| 主题 | 状态 | 用在哪 |
|---|---|---|
| BaseModel、Field 约束、model_validate | ✅ | 入参/模型输出校验 |
| 嵌套模型、列表模型 | ⬜ | 工具参数、结构化输出 |
| 校验器与序列化器 | 🔶 | 数据规范化 |
| JSON Schema 生成 | ⬜ | 工具定义给模型看（第 3 周） |
| 设置管理 BaseSettings | ⬜ | 第 2 周 |

## 五、测试

| 主题 | 状态 | 用在哪 |
|---|---|---|
| pytest 发现、断言、-v | ✅ | 全程 |
| monkeypatch 打桩 | ✅ | 模型输出边界 |
| fixture 夹具 | ⬜ | 测试复用 |
| 依赖覆盖 dependency_overrides | ⬜ | mock/真实切换 |
| 异步测试 | ⬜ | 第 2 周起 |
| 特征测试与回归保护 | ✅ | 第 1 周已实践 |

## 六、工程与工具

| 主题 | 状态 | 用在哪 |
|---|---|---|
| 虚拟环境、pyproject.toml、依赖管理 | 🔶 | 全程 |
| Git 分支、PR、Issue 流程 | ✅ | 已入仓 WORKFLOW |
| 日志 logging | ⬜ | 第 2 周起排障 |
| httpx 客户端（同步/异步、超时） | ⬜ | 第 2 周模型调用 |
| SQLite 与 SQL 基础 | ⬜ | 第 5 周持久化 |
| Docker 基础 | ⬜ | 第 11 周部署 |
| 环境变量与密钥管理 | 🔶 | 第 2 周 |

## 七、LLM 与 Agent 概念

| 主题 | 状态 | 用在哪 |
|---|---|---|
| Chat Completions 接口结构、messages 角色 | ⬜ | 第 2 周 |
| Tool Calling 协议与参数 Schema | 🔶 | 第 2–3 周，已实测一次 |
| 结构化输出与 JSON 模式 | ⬜ | 第 2 周 |
| Token、上下文窗口、温度等参数 | ⬜ | 第 2 周 |
| 流式输出协议 | 🔶 | 第 4 周，已实测 |
| Agent Loop、工具注册表 | ⬜ | 第 3 周 |
| 评估方法（用例集、通过率） | ⬜ | 第 8 周 |

## 补学顺序（进第 2 周前）

1. async/await 与事件循环
2. httpx 异步客户端与超时
3. 配置与环境变量（BaseSettings）
4. 依赖注入 Depends
5. 响应模型与嵌套模型
6. LLM 接口结构、Tool Calling、Token 概念
7. 依赖覆盖与异步测试

其余按周用到再补，每项先讲原理对照本仓库代码，再落一小步，笔记入仓。
