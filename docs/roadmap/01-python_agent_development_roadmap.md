# Python Agent 应用开发学习路线

> **学习周期：** 10 周\
> **学习投入：** 每天 3 小时，每周 7 天，共约 210 小时\
> **主要语言：** Python\
> **目标：** 能够独立设计、开发、测试、部署和维护完整的 AI Agent 应用\
> **学习方式：** 原理学习 + 编码练习 + 阶段项目

------------------------------------------------------------------------

## 1. 学习目标与总体原则

完成本路线后，应具备以下能力：

1.  使用 Python、异步编程和 HTTP 客户端构建可靠的后端程序。
2.  使用 FastAPI 将大模型和 Agent 能力封装成 API。
3.  理解并手动实现 Tool Calling、Agent Loop、状态管理和任务规划。
4.  使用 OpenAI Agents SDK 构建工具型 Agent 和多 Agent 应用。
5.  使用 LangGraph 构建可持久化、可暂停和可恢复的复杂工作流。
6.  开发 MCP Server，并让 Agent 通过 MCP 连接外部工具。
7.  构建 RAG 知识库，掌握检索、重排和评估。
8.  设计 Multi-Agent 协作、权限控制、人工审批和执行追踪。
9.  使用 PostgreSQL、Redis、任务队列、Docker 和测试工具完成工程化部署。

### 学习原则

-   **先理解原理，再学习框架。** 先手写一个最小 Agent，再使用 SDK
    和编排框架。
-   **FastAPI 从第 2 周开始贯穿全程。** 不把它留到课程末尾才学习。
-   **每周都要有可运行的成果。** 不以看完教程作为完成标准。
-   **优先掌握一个方案。**
    向量数据库、任务队列等领域先选一种完成项目，再比较其他方案。
-   **重视可靠性。**
    超时、重试、幂等、权限、日志和评估与功能开发同样重要。

------------------------------------------------------------------------

## 2. 每日学习安排

每天约 3 小时：

  时长      学习内容               要求
  --------- ---------------------- --------------------------
  40 分钟   阅读文档、理解概念     写下关键概念和疑问
  50 分钟   跟做示例               不只复制代码，理解每一步
  70 分钟   独立练习或项目开发     尽量不看答案完成
  20 分钟   测试、复盘、整理笔记   记录错误和改进点

每周建议：

-   周一至周五：学习新知识并完成小练习。
-   周六：完成本周阶段项目。
-   周日：复习、补缺、重构代码、编写 README 和测试。

------------------------------------------------------------------------

## 3. 十周总览

  ----------------------------------------------------------------------------
  周次                    核心主题                  主要成果
  ----------------------- ------------------------- --------------------------
  第 1 周                 Python 进阶与后端基础     Python 工具注册中心

  第 2 周                 FastAPI 与 LLM 应用开发   AI Chat API

  第 3 周                 Agent 底层原理            手写 Tool Calling Agent

  第 4 周                 Agent                     可保存会话和任务状态的
                          工程基础与状态持久化      Agent API

  第 5 周                 OpenAI Agents SDK         多工具、交接和安全控制的
                                                    Agent

  第 6 周                 LangGraph                 可暂停、恢复的 Agent
                                                    工作流

  第 7 周                 MCP 与 RAG                MCP 工具服务和知识库问答

  第 8 周                 Multi-Agent、评估与安全   多 Agent 研究团队

  第 9 周                 后端工程化与部署          可测试、可部署的服务

  第 10 周                综合项目                  完整 Agent 工作平台
  ----------------------------------------------------------------------------

------------------------------------------------------------------------

# 第一阶段：Python 与后端基础

## 第 1 周：Python 进阶、异步编程与 HTTP

**目标：** 补齐构建 Agent 服务所需的 Python 能力。

### 第 1 天：函数、类型注解与数据结构

学习：

-   函数定义、默认参数、关键字参数、`*args`、`**kwargs`
-   类型注解：`str`、`int`、`list`、`dict`、`Optional`、联合类型
-   `Callable`、`Any`、泛型基础
-   可变对象与不可变对象

练习：

-   编写带类型注解的计算函数。
-   编写一个接收函数作为参数的调用器。
-   使用字典管理任务信息。

### 第 2 天：面向对象与数据模型

学习：

-   类、实例、继承、组合
-   `dataclass`
-   Pydantic `BaseModel`
-   字段校验和自定义校验
-   模块与包

练习：

-   用 Pydantic 定义任务、用户和工具参数模型。
-   为输入数据增加必填字段和类型校验。

### 第 3 天：装饰器与异常处理

学习：

-   装饰器原理
-   闭包
-   自定义异常
-   `try / except / finally`
-   上下文管理器基础

练习：

-   编写一个工具注册装饰器。
-   为工具调用统一处理异常。

### 第 4 天：异步编程

学习：

-   `async` / `await`
-   协程与事件循环
-   `asyncio.gather`
-   超时与取消
-   并发和并行的区别

练习：

-   同时执行三个异步模拟工具。
-   为调用设置超时，并处理单个任务失败。

### 第 5 天：HTTP 与 API

学习：

-   HTTP 请求和响应
-   GET、POST、PUT、PATCH、DELETE
-   状态码、请求头、认证信息
-   JSON
-   REST API 基础
-   HTTPX 同步和异步客户端

练习：

-   使用 HTTPX 请求公开 API。
-   处理超时、非 2xx 响应和无效 JSON。

### 第 6 天：开发环境与工程习惯

学习：

-   Git 基础
-   虚拟环境
-   `pyproject.toml`
-   环境变量和 `.env`
-   日志基础
-   项目目录结构

练习：

-   创建 Python 项目。
-   将 API Key 放在环境变量中，不写入代码仓库。
-   建立 Git 仓库并提交代码。

### 第 7 天：阶段项目------Python 工具注册中心

功能要求：

1.  使用装饰器注册 Python 函数。
2.  根据工具名称查找函数。
3.  支持关键字参数。
4.  对未知工具返回清晰错误。
5.  统一捕获工具执行异常。
6.  为工具定义输入参数模型。
7.  至少支持一个异步工具。

验收标准：

-   能注册和执行至少 3 个工具。
-   有参数校验和异常处理。
-   有基本测试和 README。
-   不使用 Agent 框架。

推荐资料：

-   Python 教程：https://docs.python.org/3/tutorial/
-   asyncio：https://docs.python.org/3/library/asyncio.html
-   Pydantic：https://docs.pydantic.dev/latest/
-   HTTPX：https://www.python-httpx.org/
-   Git：https://git-scm.com/doc

------------------------------------------------------------------------

# 第二阶段：FastAPI 与大模型应用

## 第 2 周：FastAPI 基础与 LLM 应用开发

**目标：** 从命令行程序转向可通过 HTTP 使用的 AI 后端服务。

### 第 8 天：FastAPI 入门

学习：

-   FastAPI 项目初始化
-   路由和 APIRouter
-   GET、POST、PUT、DELETE
-   Path、Query、Body 参数
-   自动生成 OpenAPI 和 Swagger UI

练习：

-   创建 `/health` 健康检查接口。
-   创建简单的任务 CRUD API。

### 第 9 天：Pydantic 请求与响应模型

学习：

-   Request Body
-   Response Model
-   字段校验
-   嵌套模型
-   错误响应
-   数据序列化

练习：

-   定义聊天请求和聊天响应模型。
-   对空消息、过长消息和非法参数进行校验。

### 第 10 天：依赖注入与异常处理

学习：

-   `Depends`
-   依赖复用
-   配置管理
-   自定义异常处理器
-   Middleware 基础
-   CORS 基础

练习：

-   将模型客户端封装为依赖。
-   为 API 统一处理错误。

### 第 11 天：大模型 API 基础

学习：

-   模型 API 调用流程
-   System、User、Assistant 消息
-   多轮对话
-   模型参数
-   Token 与上下文窗口
-   API Key 管理
-   限流和错误处理

练习：

-   用 Python 调用所选模型提供商的 API。
-   将模型调用封装成独立服务层。

说明：优先选一个模型提供商完成练习。若使用 OpenAI，先学习 Responses
API；其他提供商也可以，但要注意接口和工具调用格式可能不同。

### 第 12 天：结构化输出与 Prompt

学习：

-   JSON Schema
-   Pydantic 结构化输出
-   Prompt 模板
-   Few-shot 示例
-   输出校验与重试
-   Prompt Injection 基础认识

练习：

-   将自然语言转换为结构化任务对象。
-   校验模型输出，不合格时进行有限次数修复。

### 第 13 天：流式响应

学习：

-   Streaming 的工作方式
-   Server-Sent Events（SSE）
-   FastAPI `StreamingResponse`
-   客户端断开连接
-   流式错误处理

练习：

-   创建一个流式聊天接口。
-   使用命令行或简单前端验证逐段输出。

### 第 14 天：阶段项目------AI Chat API

功能要求：

1.  `POST /chat`：普通聊天。
2.  `POST /chat/stream`：SSE 流式聊天。
3.  支持多轮对话输入。
4.  支持结构化输出。
5.  有统一错误处理和日志。
6.  有请求和响应模型。
7.  提供 Swagger 文档。

验收标准：

-   服务可以本地启动。
-   可以通过 Swagger 或 HTTP 客户端调用。
-   流式输出能逐段返回。
-   API Key 不会暴露在响应或代码仓库中。

推荐资料：

-   FastAPI 教程：https://fastapi.tiangolo.com/tutorial/
-   FastAPI 高级用法：https://fastapi.tiangolo.com/advanced/
-   OpenAI API 文档：https://developers.openai.com/api/docs/
-   HTTPX：https://www.python-httpx.org/

------------------------------------------------------------------------

# 第三阶段：Agent 底层原理

## 第 3 周：Tool Calling、Agent Loop 与规划

**目标：** 不依赖 Agent 框架，理解 Agent 的执行机制。

### 第 15 天：Agent 基本概念

学习：

-   普通 LLM 应用与 Agent 的区别
-   Agent 的输入、状态、模型、工具和执行器
-   Agent Loop
-   终止条件
-   最大执行步数

练习：

-   画出一次 Agent 执行的流程图。
-   将一个普通聊天程序改造成可重复执行的任务循环。

### 第 16 天：Function Calling / Tool Calling

学习：

-   工具定义
-   工具名称和描述
-   参数 Schema
-   模型返回工具调用请求
-   应用执行工具
-   将工具结果交回模型
-   多工具调用和工具结果关联

练习：

-   注册时间查询、计算和知识搜索工具。
-   让模型选择工具并执行。

### 第 17 天：Agent Loop 实现

学习：

-   模型请求与工具请求的区别
-   工具调用结果格式
-   循环执行
-   最大步数限制
-   超时和异常处理
-   终止判断

练习：

-   手写最小 Agent Loop。
-   加入最大步数和工具白名单。

### 第 18 天：ReAct 与任务规划

学习：

-   ReAct 的基本思想
-   任务拆解
-   子任务和依赖关系
-   计划生成与执行
-   重新规划
-   工具结果反馈

练习：

-   将"研究一个主题并生成报告"拆解成多个步骤。
-   让 Agent 根据中间结果调整后续步骤。

### 第 19 天：工具系统设计

学习：

-   Tool Registry
-   工具元数据
-   参数校验
-   工具权限
-   工具超时
-   重试与幂等性
-   工具调用日志

练习：

-   重构第 1 周的工具注册中心。
-   为每个工具增加描述、参数模型和权限信息。

### 第 20 天：Agent 安全与失败处理

学习：

-   最大迭代次数
-   超时
-   重试策略
-   幂等性
-   输入校验
-   Prompt Injection
-   高风险工具人工确认
-   最小权限原则

练习：

-   对文件删除、外部写入等模拟危险工具增加审批。
-   模拟模型重复调用工具的情况。

### 第 21 天：阶段项目------手写自主研究 Agent

功能：

1.  接收复杂任务。
2.  生成任务计划。
3.  调用搜索、计算等工具。
4.  根据工具结果继续执行。
5.  达到完成条件后停止。
6.  生成结构化研究报告。
7.  记录每一步工具调用和错误。

验收标准：

-   不使用 LangChain、LangGraph 或 Agents SDK。
-   至少连续执行多个工具调用。
-   有执行上限、异常处理和日志。
-   有可重复运行的测试案例。

推荐资料：

-   OpenAI
    工具调用文档：https://developers.openai.com/api/docs/guides/function-calling/
-   OpenAI Structured
    Outputs：https://developers.openai.com/api/docs/guides/structured-outputs/

------------------------------------------------------------------------

## 第 4 周：Agent 状态、记忆与持久化

**目标：** 让 Agent 从一次性脚本变成可管理、可恢复的应用。

### 第 22 天：State 与 Context

学习：

-   Agent State
-   对话历史
-   任务状态
-   用户上下文
-   执行上下文
-   Context Engineering

练习：

-   定义统一的 Agent State 数据结构。
-   区分对话消息、任务状态和用户偏好。

### 第 23 天：Memory 设计

学习：

-   短期记忆
-   长期记忆
-   对话摘要
-   用户偏好
-   记忆写入和检索
-   记忆更新和删除
-   上下文窗口管理

练习：

-   实现简单的会话摘要。
-   设计可检索的用户偏好存储接口。

### 第 24 天：PostgreSQL 基础

学习：

-   表、主键、外键
-   CRUD
-   索引
-   事务
-   SQLAlchemy 2.x 或 SQLModel
-   数据库迁移基础

练习：

-   保存用户、会话和消息。
-   为会话建立查询索引。

### 第 25 天：Redis 基础

学习：

-   Key-Value
-   TTL
-   缓存
-   简单锁
-   会话状态缓存
-   Redis 与数据库的职责区别

练习：

-   为热点会话数据添加缓存。
-   为临时任务状态设置过期时间。

### 第 26 天：FastAPI 数据库集成

学习：

-   数据库 Session 生命周期
-   依赖注入数据库连接
-   异步数据库访问基础
-   事务处理
-   数据库异常处理

练习：

-   为第 2 周的 Chat API 加入持久化。
-   服务重启后仍能查询历史会话。

### 第 27 天：Agent API 工程化

学习：

-   Agent 执行接口设计
-   会话 ID 和任务 ID
-   同步与异步任务
-   SSE 任务状态推送
-   请求取消
-   API 幂等性基础

练习：

-   将手写 Agent 接入 FastAPI。
-   为一次执行生成唯一任务 ID。

### 第 28 天：阶段项目------持久化 Agent 服务

验收要求：

-   FastAPI 提供执行接口。
-   PostgreSQL 保存会话和任务。
-   Redis 用于缓存或临时状态。
-   Agent 支持多轮上下文。
-   能查询执行状态。
-   有基本测试。

------------------------------------------------------------------------

# 第四阶段：主流 Agent 框架

## 第 5 周：OpenAI Agents SDK

**目标：** 掌握成熟 Agent SDK 的核心抽象，并理解它与手写 Agent
的对应关系。

### 第 29 天：SDK 入门

学习：

-   Agent
-   Runner
-   Instructions
-   Model
-   执行流程
-   与手写 Agent Loop 的对比

练习：

-   用 SDK 重写一个简单工具型 Agent。

### 第 30 天：Tools

学习：

-   Function Tools
-   工具参数 Schema
-   Pydantic 校验
-   工具执行结果
-   工具错误处理

练习：

-   接入搜索、计算和文件读取等安全工具。

### 第 31 天：Sessions 与对话状态

学习：

-   Session 概念
-   对话历史管理
-   持久化会话
-   会话隔离
-   多用户场景

练习：

-   为不同用户创建独立会话。
-   验证用户之间的上下文不会串线。

### 第 32 天：Handoffs

学习：

-   Agent 交接
-   专业 Agent
-   路由条件
-   上下文传递
-   交接失败处理

练习：

-   创建总控 Agent、研究 Agent 和计算 Agent。

### 第 33 天：Guardrails 与人工审批

学习：

-   输入检查
-   输出检查
-   工具调用审批
-   敏感操作确认
-   权限边界

练习：

-   为高风险工具增加审批流程。

### 第 34 天：Tracing 与测试

学习：

-   Trace 和 Span
-   模型调用追踪
-   工具调用追踪
-   失败定位
-   Agent 测试
-   成本和延迟观察

练习：

-   对一组固定任务进行测试并记录执行轨迹。

### 第 35 天：阶段项目------多功能个人助理

功能：

-   总控 Agent 负责路由。
-   搜索 Agent 负责资料检索。
-   执行 Agent 负责安全的工具操作。
-   支持多轮会话。
-   支持工具审批。
-   有执行追踪和测试。

官方资料：

-   OpenAI Agents SDK：https://openai.github.io/openai-agents-python/
-   Quickstart：https://openai.github.io/openai-agents-python/quickstart/

------------------------------------------------------------------------

## 第 6 周：LangGraph

**目标：** 掌握有状态、可持久化、可暂停和可恢复的工作流。

### 第 36 天：Graph 基础

学习：

-   State
-   Node
-   Edge
-   StateGraph
-   START 和 END

练习：

-   创建两个节点组成的工作流。

### 第 37 天：条件路由

学习：

-   Conditional Edges
-   动态分支
-   路由函数
-   Command 基础

练习：

-   根据问题类型进入搜索、计算或直接回答节点。

### 第 38 天：State 管理

学习：

-   TypedDict
-   State 更新
-   Reducer
-   消息状态
-   多节点数据共享

练习：

-   让多个节点共同维护一个任务状态。

### 第 39 天：Checkpointing

学习：

-   Checkpointer
-   Thread ID
-   状态保存
-   执行恢复
-   持久化后端

练习：

-   中断工作流后恢复执行。

### 第 40 天：Interrupt 与人工介入

学习：

-   Interrupt
-   Resume
-   人工审批
-   审批结果处理

练习：

-   在执行外部写入操作前暂停并等待批准。

### 第 41 天：高级编排

学习：

-   Subgraph
-   并行节点
-   重试
-   错误分支
-   Workflow 与 Agent 的区别
-   长时间运行任务设计

练习：

-   并行执行多个研究任务并汇总结果。

### 第 42 天：阶段项目------可恢复的研究工作流

功能：

1.  接收研究任务。
2.  规划并拆分子任务。
3.  并行执行研究。
4.  汇总和审核结果。
5.  人工审批。
6.  保存状态并支持恢复。
7.  记录执行过程。

官方资料：

-   LangGraph：https://docs.langchain.com/oss/python/langgraph/overview

------------------------------------------------------------------------

# 第五阶段：MCP、RAG 与 Multi-Agent

## 第 7 周：MCP 与 RAG

### 第 43 天：MCP 架构

学习：

-   Host、Client、Server
-   Tools、Resources、Prompts
-   生命周期
-   Transport
-   权限和安全边界

### 第 44 天：MCP Server

练习：

-   使用 Python MCP SDK 创建 Server。
-   注册文件查询或知识搜索工具。
-   定义输入 Schema。
-   返回结构化结果。

### 第 45 天：MCP Client

学习：

-   连接 MCP Server
-   发现工具
-   调用工具
-   处理结果
-   连接管理
-   多 Server 场景

### 第 46 天：RAG 基础

学习：

-   文档解析
-   Chunking
-   Embedding
-   向量检索
-   Top-K
-   相似度
-   检索结果注入上下文

### 第 47 天：向量数据库

建议先选择一种：

-   Qdrant：适合独立部署和学习向量检索。
-   pgvector：适合希望统一使用 PostgreSQL 的项目。
-   Chroma：适合快速做本地原型。

练习：

-   导入 Markdown 文档。
-   生成 Embedding。
-   实现语义搜索。

### 第 48 天：RAG 进阶

学习：

-   BM25
-   Hybrid Search
-   Reranking
-   Metadata Filtering
-   Query Rewrite
-   引用来源
-   检索评估

### 第 49 天：阶段项目------知识库 Agent

功能：

-   上传 PDF、Markdown、TXT。
-   文档解析和切分。
-   Embedding 和向量存储。
-   语义检索。
-   生成带来源的回答。
-   通过 FastAPI 提供接口。
-   将知识搜索封装成 MCP 工具。

推荐资料：

-   MCP：https://modelcontextprotocol.io/
-   MCP Python SDK：https://py.sdk.modelcontextprotocol.io/
-   Qdrant：https://qdrant.tech/documentation/
-   pgvector：https://github.com/pgvector/pgvector
-   Ragas：https://docs.ragas.io/en/stable/

## 第 8 周：Multi-Agent、评估与安全

### 第 50 天：Multi-Agent 模式

学习：

-   Single Agent 与 Multi-Agent
-   Supervisor
-   Handoff
-   Agent-as-Tool
-   分层 Agent

### 第 51 天：Agent 分工

练习：

-   Researcher：搜集资料。
-   Analyst：分析资料。
-   Writer：撰写报告。
-   Reviewer：检查结果。

### 第 52 天：任务调度

学习：

-   任务依赖
-   并行执行
-   任务分配
-   任务队列
-   结果合并
-   失败恢复

### 第 53 天：Agent 通信和共享状态

学习：

-   消息传递
-   共享状态
-   上下文传递
-   结果验证
-   协作冲突处理

### 第 54 天：Agent Evaluation

学习：

-   任务成功率
-   工具选择准确率
-   参数正确率
-   任务完成率
-   回答质量
-   延迟
-   Token 成本
-   回归测试

练习：

-   建立至少 20 条固定测试任务。
-   记录每次版本的成功率和失败案例。

### 第 55 天：Agent 安全

学习：

-   最小权限原则
-   工具白名单
-   敏感操作审批
-   用户数据隔离
-   Prompt Injection
-   工具输出不可信处理
-   记忆污染风险

### 第 56 天：阶段项目------多 Agent 研究团队

流程：

1.  Planner 规划任务。
2.  Researcher 搜集资料。
3.  Analyst 分析数据。
4.  Reviewer 审核结论。
5.  Writer 生成报告。

要求：

-   支持并行研究。
-   有明确的 Agent 职责。
-   有失败处理和重试。
-   有执行追踪。
-   有人工审批。
-   有固定评估数据集。

------------------------------------------------------------------------

# 第六阶段：工程化与综合项目

## 第 9 周：生产级后端工程化

**目标：** 让 Agent 服务具备可测试、可维护和可部署能力。

  天数       主题             学习与练习
  ---------- ---------------- ------------------------------------------
  第 57 天   FastAPI 进阶     Lifespan、Middleware、依赖注入、认证
  第 58 天   PostgreSQL       事务、索引、连接池、迁移
  第 59 天   Redis            缓存、锁、任务状态
  第 60 天   任务队列         学习 Celery 或 ARQ，理解重试和持久化任务
  第 61 天   测试             pytest、单元测试、集成测试、API 测试
  第 62 天   Docker           Dockerfile、Compose、环境配置
  第 63 天   可观测性与部署   结构化日志、指标、追踪、健康检查、部署

重要工程原则：

-   FastAPI `BackgroundTasks`
    适合轻量后台工作，不应被当作可靠的长时间任务队列。
-   长时间 Agent 任务要考虑持久化、重试、取消、幂等和恢复。
-   不要把模型调用、数据库访问和业务路由全部写在同一个 API 函数里。
-   不要在日志中记录 API Key、密码或不必要的个人数据。

推荐资料：

-   FastAPI：https://fastapi.tiangolo.com/
-   PostgreSQL：https://www.postgresql.org/docs/
-   Redis：https://redis.io/docs/latest/
-   Celery：https://docs.celeryq.dev/
-   ARQ：https://arq-docs.helpmanual.io/
-   pytest：https://docs.pytest.org/
-   Docker：https://docs.docker.com/get-started/

## 第 10 周：毕业项目------AI Agent 工作平台

**目标：** 将前九周的知识整合为一个完整应用。

### 10.1 功能需求

  模块         功能
  ------------ --------------------------
  用户系统     用户身份、认证、权限
  对话系统     多轮聊天、流式响应
  Agent 系统   规划、执行、协作
  工具系统     Function Calling、MCP
  知识库       文档导入、RAG、引用
  记忆系统     会话记忆、长期记忆
  工作流       状态管理、暂停、恢复
  安全系统     权限检查、人工审批
  评估系统     测试集、成功率、成本统计
  运维系统     日志、追踪、健康检查

### 10.2 推荐架构

``` text
Web / CLI Client
       |
       v
    FastAPI
       |
       v
Authentication / API Layer
       |
       v
Agent Orchestrator
       |
       +---------------------+
       |          |          |
       v          v          v
    Planner   Researcher   Executor
       |          |          |
       +----------+----------+
                  |
                  v
             Tool Registry
                  |
          +-------+-------+
          |       |       |
          v       v       v
         MCP     RAG   External APIs
          |       |       |
          +-------+-------+
                  |
                  v
        PostgreSQL / Redis
                  |
                  v
          Task Queue / Worker
                  |
                  v
          Logs / Tracing / Eval
```

### 10.3 毕业验收

-   能创建并管理用户会话。
-   能通过 FastAPI 调用 Agent。
-   能流式返回执行结果。
-   能调用多个工具。
-   能连接 MCP Server。
-   能检索知识库并引用来源。
-   能执行多 Agent 工作流。
-   能暂停和恢复任务。
-   能对高风险操作进行人工审批。
-   能追踪执行过程并统计成本。
-   有自动化测试。
-   能通过 Docker 部署。

------------------------------------------------------------------------

## 4. 最终技术栈清单

  领域          推荐技术                      学习要求
  ------------- ----------------------------- ----------------
  语言          Python                        熟练
  类型与校验    Pydantic                      熟练
  异步          asyncio                       熟练
  HTTP 客户端   HTTPX                         熟练
  后端          FastAPI                       熟练
  模型接口      OpenAI API 或其他兼容提供商   熟练
  Agent SDK     OpenAI Agents SDK             掌握
  工作流        LangGraph                     掌握
  工具协议      MCP                           掌握
  检索增强      RAG                           掌握
  数据库        PostgreSQL                    掌握
  缓存          Redis                         掌握
  向量检索      Qdrant 或 pgvector            掌握一种
  任务队列      Celery 或 ARQ                 了解并完成实践
  测试          pytest                        熟练
  容器          Docker / Compose              熟练
  版本管理      Git                           熟练

------------------------------------------------------------------------

## 5. 建议的项目目录结构

最终项目可以采用以下结构，学习过程中逐步扩展，不必一开始全部创建：

``` text
agent-platform/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   └── dependencies.py
│   ├── agents/
│   │   ├── planner.py
│   │   ├── researcher.py
│   │   ├── analyst.py
│   │   └── executor.py
│   ├── tools/
│   │   ├── registry.py
│   │   └── builtin/
│   ├── workflows/
│   │   └── research_graph.py
│   ├── memory/
│   ├── rag/
│   ├── mcp/
│   ├── database/
│   ├── security/
│   ├── evaluation/
│   └── core/
├── tests/
├── migrations/
├── scripts/
├── docker/
├── pyproject.toml
├── Dockerfile
├── compose.yaml
└── README.md
```

建议保持分层：

-   API 层：处理 HTTP 请求、认证和响应。
-   Service 层：承载业务逻辑。
-   Agent 层：负责模型交互和任务执行。
-   Tool 层：封装外部能力。
-   Repository 层：访问数据库。
-   Workflow 层：编排长流程。
-   Evaluation 层：测试和评估。

------------------------------------------------------------------------

## 6. 学习成果检查表

完成一项后打勾：

-   [ ] 能独立调用大模型 API。
-   [ ] 能实现流式输出和结构化输出。
-   [ ] 能使用 FastAPI 开发 REST API。
-   [ ] 能使用 Pydantic 校验数据。
-   [ ] 能实现 SSE 流式响应。
-   [ ] 能手动实现 Agent Loop。
-   [ ] 能实现 Function Calling。
-   [ ] 能设计 Tool Registry。
-   [ ] 能实现会话记忆和任务状态。
-   [ ] 能使用 PostgreSQL 保存会话和任务。
-   [ ] 能使用 Redis 做缓存或状态管理。
-   [ ] 能使用 OpenAI Agents SDK。
-   [ ] 能使用 LangGraph 构建复杂工作流。
-   [ ] 能开发 MCP Server 和 Client。
-   [ ] 能构建 RAG 知识库。
-   [ ] 能实现 Multi-Agent 协作。
-   [ ] 能实现人工审批和权限控制。
-   [ ] 能建立 Agent 自动化评估。
-   [ ] 能使用 pytest 编写测试。
-   [ ] 能使用 Docker 部署完整应用。

------------------------------------------------------------------------

## 7. 开始学习：第一天实战任务

### 主题：Python 函数、类型注解与装饰器

先完成下面的工具注册程序：

``` python
tools = {}

def register_tool(func):
    # 将函数注册到 tools 字典
    pass

@register_tool
def add(a: int, b: int) -> int:
    return a + b

@register_tool
def multiply(a: int, b: int) -> int:
    return a * b

def execute_tool(name: str, **kwargs):
    # 根据名称查找工具并执行
    pass

print(execute_tool("add", a=10, b=20))
# 30

print(execute_tool("multiply", a=5, b=6))
# 30
```

完成标准：

1.  能注册任意 Python 函数。
2.  能根据字符串名称查找工具。
3.  能传入关键字参数并执行。
4.  找不到工具时能给出清晰错误。
5.  理解装饰器为什么可以实现自动注册。

完成后，给代码补充类型注解和测试。

------------------------------------------------------------------------

## 8. 学习过程中的重要提醒

1.  10 周是高强度入门到综合实践计划，不代表 210 小时就能精通所有生产级
    Agent 技术。完成后仍需要通过真实项目继续积累经验。
2.  框架和模型 API 更新较快，学习时以官方文档当前版本为准。
3.  不要同时追逐多个 Agent 框架。先掌握底层原理，再深入 Agents SDK 和
    LangGraph。
4.  不要把 Multi-Agent 当成默认架构。先证明单 Agent
    无法满足需求，再引入多 Agent。
5.  把安全、可观测性、评估和成本控制纳入设计，而不是等上线后补救。
6.  每个项目都保留代码、测试、README、架构图和已知问题。

**最终目标：** 不只是会调用模型或使用 Agent
框架，而是能够独立完成从需求分析、架构设计、Agent 实现、API
开发、数据持久化、测试评估到部署运维的完整开发流程。
