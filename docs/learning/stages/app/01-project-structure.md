# 01 项目结构与配置管理

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套参考：`app-lab/01-project-structure/main.py`（`python app-lab/01-project-structure/main.py`）。动手对象：仓库根 `app/` 自己的项目，重点 `app/main.py`、`app/core/config.py`。

> 本篇是任务单，不讲概念：分层、依赖注入、配置与环境变量已在阶段 1 学完（回链见下）。这里只在自己的项目上把结构梳理一遍、把配置归口做实。

## 目标

- 摸清 `app/` 的分层与依赖方向，能指出任意文件属于哪层、依赖谁；
- 确认全部配置只从一处读环境变量、启动时校验，坏配置启动即失败；
- 亲手给项目加一个新配置字段，走完「环境变量 → `Settings` → 校验 → 使用 → 测试」全链路；
- 确认密钥不出现在代码、repr、日志与 `/health` 响应里。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例**：`python app-lab/01-project-structure/main.py`，确认断言全过；对照代码示例里的 `LAYERS`，列出它与 `app/` 实际目录的对应关系。
2. **画分层表**：逐个打开 `app/main.py`、`app/core/`、`app/agent/`、`app/persistence/`、`app/models/`、`app/api/`，在一张表里写清每层职责与它 import 的下层；发现下层 import 上层、路由里写业务规则或 SQL 的地方，记下来并改掉（或写明暂不改的理由）。
3. **查配置归口**：在仓库根执行 `grep -rn "os.environ\|os.getenv" app/`，确认只有 `app/core/config.py` 的 `Settings.from_env()` 在读；别处有读的，改成接收 `Settings` 或具体数值。
4. **加一个新配置字段**：选一个真实要用的开关（如每分钟限流次数 `rate_limit_per_minute`，0 表示关闭）：在 `Settings` 加字段与默认值 → `from_env()` 解析对应环境变量 → `__post_init__` 校验范围（负数、非数字启动即抛 `ValueError` 并指出字段）→ 在使用处接上 → 在 `tests/test_config.py` 补正常值与坏值两条用例。
5. **验证应用工厂注入**：读 `app/main.py` 的 `create_app()` 签名，写一小段脚本或用现有测试证明：注入内存 repository 与 mock 模型时应用能离线启动；不传参数时走 `Settings.from_env()` 默认路径。
6. **坏配置与密钥自查**：分别用写坏的环境变量（如模式名拼错、步数超范围）启动，确认启动失败且报错指出字段；再 grep 代码、打印 `repr(settings)`、请求 `/health`，三处都搜不到密钥原文。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [大型应用拆分：APIRouter 分模块](../stage1/42-bigger-applications.md)——分模块与目录组织；
- [配置与环境变量](../stage2/27-settings.md)——`Settings` 与环境变量的框架接法；
- [依赖注入入门](../stage1/28-dependencies.md)、[带 yield 的依赖](../stage1/33-dependencies-dependencies-with-yield.md)——`create_app()` 注入与资源启停的原理。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

配套示例 `app-lab/01-project-structure/main.py` 节选：

```python
# 分层：路由只做 HTTP 翻译，业务在 service，存储在 repository，
# 配置在 core。依赖方向单向向下，下层不知道上层存在。
LAYERS = {
    "app/main.py": "入口：create_app() 组装依赖、挂路由与中间件",
    "app/core/": "配置、鉴权、错误信封等横切设施",
    "app/agent/": "业务：Agent 循环与服务层",
    "app/persistence/": "存储：repository 隔离 SQL",
    "app/models/": "外部模型客户端（契约与实现分离）",
    "tests/": "离线测试，注入假依赖",
}
```

项目代码 `app/main.py` 节选：

```python
def create_app(
    settings: Settings | None = None,
    *,
    model_client: ModelClient | None = None,
    tool_registry: ToolRegistry | None = None,
    repository: SQLiteRepository | None = None,
    rag_service: RagService | None = None,
) -> FastAPI:
    active_settings = settings or Settings.from_env()
    active_model_client = model_client or build_model_client(active_settings)
    active_tool_registry = tool_registry or build_default_registry(
        default_timeout_seconds=active_settings.tool_timeout_seconds,
    )
    owns_repository = repository is None
    active_repository = repository or SQLiteRepository(
        active_settings.database_path,
        approval_ttl_seconds=active_settings.approval_ttl_seconds,
        idempotency_retention_seconds=(
            active_settings.idempotency_retention_seconds
        ),
    )
    active_rag_service = rag_service or RagService(
        active_settings.knowledge_path,
        active_model_client,
    )
```

配套示例 `app-lab/01-project-structure/main.py` 节选：

```python
    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Settings":
        """唯一读环境变量的地方；其余代码只拿 Settings 对象。"""
        raw_steps = env.get("AGENT_AGENT_MAX_STEPS", "").strip()
        return cls(
            model_mode=env.get("AGENT_MODEL_MODE", "auto").strip().lower()
            or "auto",
            database_path=env.get("AGENT_DATABASE_PATH") or "data/agent.db",
            max_agent_steps=int(raw_steps) if raw_steps else 6,
            model_api_key=env.get("AGENT_MODEL_API_KEY", ""),
        )
```

配套示例 `app-lab/01-project-structure/main.py` 节选：

```python
def main() -> None:
    default = Settings.from_env({})
    assert default.effective_model_mode == "mock"  # 无 Key 回退 mock
    real = Settings.from_env(
        {"AGENT_MODEL_MODE": "real", "AGENT_MODEL_API_KEY": "sk-demo",
         "AGENT_AGENT_MAX_STEPS": "9"}
    )
    assert real.effective_model_mode == "real" and real.max_agent_steps == 9
    assert "sk-demo" not in repr(real)  # 密钥不进 repr/日志
    for bad_env in ({"AGENT_MODEL_MODE": "prod"},
                    {"AGENT_AGENT_MAX_STEPS": "99"},
                    {"AGENT_AGENT_MAX_STEPS": "abc"}):
        try:
            Settings.from_env(bad_env)
        except ValueError:
            pass
        else:
            raise AssertionError(f"坏配置应启动失败：{bad_env}")
```

## 验收标准

- [ ] 分层表完成：任意抽一个 `app/` 文件，能说出它在哪层、依赖谁、被谁依赖，无环依赖；
- [ ] `grep -rn "os.environ" app/` 只剩配置层一处；
- [ ] 新配置字段全链路接通：改环境变量重启后行为随之变化，写坏值启动失败并指出字段，`tests/test_config.py` 新增用例全绿；
- [ ] 能演示注入假依赖离线启动应用，并说清 `create_app()` 各注入参数替换什么；
- [ ] 代码、repr、日志、`/health` 响应里都搜不到密钥；
- [ ] 参考示例 `python app-lab/01-project-structure/main.py` 断言全过。

## 进阶任务

- 配置分环境：`dev` / `test` / `prod` 三套配置，启动时打印当前环境与关键开关（不打印密钥）。
- 给配置加校验：必填项缺失或类型不对时启动直接报错，并写一个测试覆盖。
- 把硬编码的路径、端口、超时全部收进配置，代码里不再出现魔法数字。

验收：切换环境变量能换配置；故意删掉必填项，服务拒绝启动且报错能看懂。

## 常见坑

- 配置散落各处读环境变量：同一个变量多处解析、默认值不一致，改配置时漏一处行为就漂移。只在 `from_env` 读一次。
- 坏配置静默回退默认值：写错的 `AGENT_ORCHESTRATOR` 若悄悄变回 manual，问题会被藏到最难查的时候。未知值直接抛错。
- 把密钥写进代码或 `.env` 提交进 Git：密钥只放本地环境；`.env` 进 `.gitignore`，镜像构建上下文也要排除（第 06 节）。
- 打印整个配置对象调试：repr 里带密钥就进了日志。敏感字段默认不进 repr。
- 路由里写业务、业务里拼 SQL：短期省事，长期每层都测不了。按依赖方向放代码。
- 全局单例 app 无法注入：测试被迫连真实依赖。工厂函数 + 可选参数注入是标准解法。

## 加深：配置与环境管理

配置是应用与部署环境之间的合同：同一份代码、同一镜像，靠配置区分开发/测试/生产。原则只有三条：**配置与代码分离**（十二要素）、**启动时全量校验**（坏配置不许带病上线）、**密钥不落盘不入日志**。

### 环境分层与优先级

| 来源 | 用途 | 优先级 |
|---|---|---|
| 代码默认值 | 本地能跑的兜底 | 最低 |
| `.env` 文件 | 本地开发覆盖 | 中 |
| 进程环境变量 | 容器/CI 注入 | 高 |
| 密钥管理服务 | 生产密钥轮换 | 最高（只注入环境变量） |

Spring 对照：`application.yml` + profile ≈ 默认值 + `.env`；`SPRING_PROFILES_ACTIVE` 与环境变量覆盖 ≈ 进程环境变量；`@ConfigurationProperties` 启动校验 ≈ `Settings.__post_init__`。区别：Python 没有 profile 机制，靠环境变量本身区分，不要在代码里写 `if env == "prod"` 分叉业务。

### 动手任务

1. 列出全部环境变量清单（名、类型、默认、是否必填、是否密钥），与 `Settings` 字段逐一对账，清单外变量视为 bug；
2. 给每个字段补边界校验：端口范围、URL 格式、超时为正、枚举值白名单，报错信息必须指出字段名与收到的值（密钥只报字段名不报值）；
3. 区分三类配置：启动期固定（端口、数据库路径）、运行期可调（限流、步数上限）、密钥（API key、JWT 密钥）；运行期可调项写明改后是否需重启；
4. 写一条测试：缺必填项、类型错误、越界值三种坏配置都启动失败；密钥字段的 `repr` 与日志输出不含原文。

### 验收标准

- [ ] 环境变量清单与 `Settings` 字段一一对应，无清单外读取；
- [ ] 三种坏配置启动即失败且报错指名道姓；
- [ ] 换一套环境变量（不改代码）能把应用从 mock 切到真实模型、从本地库切到另一路径；
- [ ] 全仓 grep 不到真实密钥，`.env` 在 `.gitignore` 里。

<details class="fold-quote"><summary>补充：为什么不用配置文件存生产密钥</summary>

配置文件会进镜像、进备份、进工单截图，扩散面不可控。环境变量由部署平台注入，轮换只改平台配置并重启；更进一步用密钥管理服务（Vault、云 KMS）动态下发，应用启动时拉取、内存持有。无论哪种，代码里只出现变量名，永不出现值。

</details>
