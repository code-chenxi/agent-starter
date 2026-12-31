# 阶段 2 应用开发 · 01：项目结构与配置管理

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`app-lab/01-project-structure/main.py`（纯标准库，`python app-lab/01-project-structure/main.py`）。项目落点：`app/main.py`、`app/core/config.py`。

## 本节目标

- 能按职责把应用拆层，并说清依赖方向为什么只能单向向下；
- 能把全部配置归口到一个不可变 `Settings`，只从环境变量读取、启动时校验；
- 能区分配置与密钥：密钥只进环境变量，不进代码、Git、日志与响应；
- 能用工厂函数组装应用，让测试注入假依赖、离线运行。

## 这篇学什么

阶段 1 的例子大多是单个 `main.py`。应用一长大，路由、业务、存储、外部调用、配置全挤在一起，改一处怕碰坏另一处，测试也无从下手。这一节解决两个地基问题：代码放哪（结构），运行参数从哪来（配置）。后面的数据库、认证、缓存、部署都建立在这两件事上：换数据库连接串、开关鉴权、调超时上限，本质都是改配置；新增一层能力，本质是往结构里放对位置。

| 知识点 | 要弄清的问题 | 在本项目里的落点 |
|---|---|---|
| 分层与依赖方向 | 路由、业务、存储、外部客户端各管什么，谁能依赖谁 | `app/main.py` 组装，`app/agent/`、`app/persistence/`、`app/models/` 分工 |
| 应用工厂 | 为什么用 `create_app()` 而不是模块级全局 app | `app/main.py` 的 `create_app(settings, model_client, tool_registry, repository, rag_service)` |
| 配置归口 | 环境变量只在哪一处读，其余代码拿什么 | `app/core/config.py` 的 `Settings.from_env()` |
| 启动校验 | 坏配置何时失败、失败成什么样 | `Settings.__post_init__` 与一排 `validate_*` 函数 |
| 密钥卫生 | Key 怎样保证不出现在 repr、日志、`/health` | `Settings` 字段处理 + `tests/test_config.py` |
| 模式回退 | 没 Key 时为什么还能起服务、怎样不误判 | `effective_model_mode` / `fell_back_to_mock` 属性 |

## 概念讲解

### 分层：每层只管一段，依赖单向向下

本项目的目录就是分层表（示例 `app-lab/01-project-structure/main.py` 的 `LAYERS` 是它的缩略版）：

- `app/main.py`：入口层。`create_app()` 读配置、组装依赖、挂路由与中间件、管 lifespan 启停。路由函数只做 HTTP 翻译：解析请求、调业务、把结果与错误翻译成状态码，不写业务规则、不写 SQL。
- `app/core/`：横切设施。`config.py` 配置、`auth.py` 鉴权、`errors.py`/`error_handlers.py` 错误信封、`rate_limit.py` 限流、`cors.py` 跨域。它们被各层使用，但不反过来依赖业务。
- `app/agent/`：业务层。`loop.py` 的 `AgentLoop`、`service.py` 的 `AgentService`、`execution.py` 的执行编排——「一次 Agent 运行怎么走」全在这里。
- `app/persistence/`：存储层。`repository.py` 的 `SQLiteRepository` 把 SQL 关在门内（第 02 节细讲）。
- `app/models/`：外部服务客户端。`base.py` 定义 `ModelClient` 契约，`mock.py` 与 `openai_compat.py` 是两种实现，`factory.py` 的 `build_model_client()` 按配置选一个。
- `app/tools/`、`app/rag/`、`app/mcp/`、`app/approvals/`、`app/observability/`、`app/evaluation/`、`app/deployment/`：各自一块能力，边界清晰。

依赖方向是入口 → 业务 → 存储/外部客户端。业务层不知道 HTTP 的存在（`AgentLoop` 不 import FastAPI 的请求对象），存储层不知道业务规则。好处是可测：测循环时注入假模型与假工具，不用起 HTTP；测 repository 时不用起应用。判断一段代码放哪，只问一句：它依赖什么、被谁依赖？如果放进去会形成环依赖，就是放错了层。

### 应用工厂：组装与使用分离

`create_app()` 的签名值得细看：参数全是可选的依赖（`settings`、`model_client`、`tool_registry`、`repository`、`rag_service`），不传就按配置现造，传了就用注入的。生产启动走默认路径（`Settings.from_env()` + `build_model_client()` + `build_default_registry()` + `SQLiteRepository(...)`），测试则注入内存数据库、mock 模型、假注册表，整条链路离线确定。这就是依赖注入在应用级的应用：组装只发生在一处，其余代码拿到的是现成的协作者，不自己 new。

lifespan 也归工厂管：启动时 `reconcile_interrupted_work()` 收拾上次中断的任务、按配置做保留期清理；关闭时先排空在途运行（`InFlightTracker.drain()`），再依次关工具注册表、模型客户端、自己拥有的 repository。资源谁创建谁关闭、注入的归调用方——所有权写在代码里，而不是靠约定俗成。

### 配置归口：环境变量只读一次

`app/core/config.py` 的 `Settings` 是 `@dataclass(frozen=True, slots=True)`：不可变，构造后谁也不能偷偷改。`Settings.from_env()` 是全项目唯一读 `os.environ` 的地方，把 `AGENT_MODEL_MODE`、`AGENT_DATABASE_PATH`、`AGENT_AGENT_MAX_STEPS` 等一排变量解析成带类型的字段；其余代码只接收 `Settings` 对象或具体数值，不再碰环境变量。这样配置来源只有一个，测试传一个 dict 就能造任意配置（示例的 `Settings.from_env(env)` 就是这个形状）。

用 pydantic-settings 的项目是同一思想：一个 `BaseSettings` 类声明字段与环境变量前缀，校验交给 Pydantic。本项目手写 dataclass + 校验函数，是因为校验规则细（数值范围、URL 形状、来源白名单），手写更直白；思想不变：声明、解析、校验收在一处。

### 启动校验：坏配置早失败、响亮失败

`Settings.__post_init__` 对每个字段做范围与形状校验：`max_agent_steps` 必须 1–20、`approval_ttl_seconds` 1–2592000、超时与成本必须有限数、bool 不能冒充整数（先查 bool 再查 int，顺序与第 04 节的数值边界同理）、`orchestrator` 只接受已知值、真实模式下 `model_base_url` 过 `validate_model_base_url()` 防把 Key 发到不该发的地方。写错配置的结果是启动即抛 `ValueError` 并指出字段，而不是运行到半路行为诡异。配置错误越早暴露，定位成本越低。

### 密钥卫生与模式回退

`model_api_key` 与 `api_token` 只从环境变量进 `Settings`，且被刻意排除在 repr、日志与 `/health` 响应之外（`tests/test_config.py` 有专门用例盯着）。原则是：密钥的每条输出路径都要排查一遍——打印配置、异常信息、健康检查、错误响应，任何一处漏了都等于公开。

`effective_model_mode` 处理一个现实问题：`auto`/`real` 模式但没配 Key 时回退 mock，服务照常起、测试照常绿；代价是可能误以为在调真实模型。`fell_back_to_mock` 与 `/health` 暴露的 mode 就是为此：验证真实调用前先看 mode 是不是 `real`。

## 动手练习

1. 跑示例，逐条对照断言：无 Key 回退、坏模式/超范围步数/非数字步数三种启动失败、密钥不进 repr。
2. 打开 `app/core/config.py`，找 `Settings.from_env()` 里三个你没见过的环境变量，说清默认值与校验范围；再在 `compose.yaml` 里找到它们怎样注入容器。
3. 给示例的 `Settings` 加一个字段（如 `rate_limit_per_minute`，0 表示关闭），在 `__post_init__` 校验非负、在 `from_env` 解析，并补一条坏值断言。
4. 在项目里 grep `os.environ`，确认只有配置层在读；若发现别处在读，想想它为什么绕过了归口。

## 常见坑

- 配置散落各处读环境变量：同一个变量多处解析、默认值不一致，改配置时漏一处行为就漂移。只在 `from_env` 读一次。
- 坏配置静默回退默认值：写错的 `AGENT_ORCHESTRATOR` 若悄悄变回 manual，问题会被藏到最难查的时候。未知值直接抛错。
- 把密钥写进代码或 `.env` 提交进 Git：密钥只放本地环境；`.env` 进 `.gitignore`，镜像构建上下文也要排除（第 06 节）。
- 打印整个配置对象调试：repr 里带密钥就进了日志。敏感字段默认不进 repr。
- 路由里写业务、业务里拼 SQL：短期省事，长期每层都测不了。按依赖方向放代码。
- 全局单例 app 无法注入：测试被迫连真实依赖。工厂函数 + 可选参数注入是标准解法。

## 验收

- [ ] 能画出本项目分层并指出任意一个文件的层与依赖方向；
- [ ] 能说清 `create_app()` 的注入参数各自替换什么、测试为什么离线；
- [ ] 改一个环境变量（如 `AGENT_AGENT_MAX_STEPS=9`）重启后行为随之变化，写坏值则启动失败并指出字段；
- [ ] 在代码、日志、`/health` 响应里都搜不到密钥；
- [ ] 示例 `python app-lab/01-project-structure/main.py` 断言全过，并能解释每条断言对应项目哪段代码。
