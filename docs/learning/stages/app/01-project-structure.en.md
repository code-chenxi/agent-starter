# 01 Project Structure and Configuration Management

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/01-project-structure/main.py` (`python app-lab/01-project-structure/main.py`). Hands-on target: your own project in `app/` at the repository root, focusing on `app/main.py` and `app/core/config.py`.

> This article is a task sheet, not a concept lesson: layering, dependency injection, configuration, and environment variables were already covered in Stage 1 (see links back below). Here you only sort out the structure of your own project and make configuration consolidation real.

## Goals

- Get clear on the layering and dependency direction of `app/`, and be able to point out which layer any file belongs to and what it depends on;
- Confirm that all configuration reads environment variables from only one place and is validated at startup, so bad configuration fails at startup;
- Add a new configuration field to the project yourself, walking the full chain "environment variable → `Settings` → validation → use → test";
- Confirm that secrets do not appear in code, repr, logs, or the `/health` response.

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/01-project-structure/main.py`, confirm all assertions pass; compare against the `LAYERS` in the code example and list how it maps to the actual `app/` directories.
2. **Draw a layering table**: Open `app/main.py`, `app/core/`, `app/agent/`, `app/persistence/`, `app/models/`, and `app/api/` one by one, and write clearly in a table each layer's responsibility and the lower layers it imports; where you find a lower layer importing an upper layer, or business rules or SQL written in routes, note it down and fix it (or write down the reason for not fixing it yet).
3. **Check configuration consolidation**: At the repository root, run `grep -rn "os.environ\|os.getenv" app/` and confirm that only `Settings.from_env()` in `app/core/config.py` reads them; where anything else reads them, change it to receive `Settings` or a concrete value.
4. **Add a new configuration field**: Pick a switch you will actually use (for example, a per-minute rate limit `rate_limit_per_minute`, where 0 means off): add the field and a default value to `Settings` → parse the corresponding environment variable in `from_env()` → validate the range in `__post_init__` (negative numbers and non-numbers throw a `ValueError` at startup naming the field) → wire it up at the place of use → add two test cases, a normal value and a bad value, in `tests/test_config.py`.
5. **Verify application factory injection**: Read the signature of `create_app()` in `app/main.py`, and write a small script or use existing tests to prove: when an in-memory repository and a mock model are injected, the application can start offline; when no parameters are passed, it takes the `Settings.from_env()` default path.
6. **Bad configuration and secret self-check**: Start up with deliberately broken environment variables (for example, a misspelled mode name, a step count out of range) and confirm startup fails and the error names the field; then grep the code, print `repr(settings)`, and request `/health` — the secret plaintext should not be findable in any of the three places.

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [Splitting a Large Application: APIRouter Modules](../stage1/42-bigger-applications.en.md) — splitting into modules and organizing directories;
- [Configuration and Environment Variables](../stage2/27-settings.en.md) — the framework wiring for `Settings` and environment variables;
- [Introduction to Dependency Injection](../stage1/28-dependencies.en.md), [Dependencies with yield](../stage1/33-dependencies-dependencies-with-yield.en.md) — the principles behind `create_app()` injection and resource startup/shutdown.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the companion example `app-lab/01-project-structure/main.py`:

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

Excerpt from the project code `app/main.py`:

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

Excerpt from the companion example `app-lab/01-project-structure/main.py`:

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

Excerpt from the companion example `app-lab/01-project-structure/main.py`:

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

## Acceptance Criteria

- [ ] Layering table complete: pick any `app/` file at random and you can say which layer it is in, what it depends on, and what depends on it, with no circular dependencies;
- [ ] `grep -rn "os.environ" app/` leaves only one place, in the configuration layer;
- [ ] The new configuration field is wired through the full chain: after changing the environment variable and restarting, behavior changes accordingly; a bad value fails at startup and names the field; the new test cases in `tests/test_config.py` are all green;
- [ ] You can demonstrate starting the application offline with fake dependencies injected, and explain what each injection parameter of `create_app()` replaces;
- [ ] No secret can be found in code, repr, logs, or the `/health` response;
- [ ] All assertions in the reference example `python app-lab/01-project-structure/main.py` pass.

## Advanced Tasks

- Configuration per environment: three sets of configuration, `dev` / `test` / `prod`; at startup, print the current environment and key switches (do not print secrets).
- Add validation to configuration: when a required item is missing or has the wrong type, startup errors out directly, and write a test covering it.
- Pull all hard-coded paths, ports, and timeouts into configuration, so no magic numbers remain in the code.

Acceptance: switching environment variables switches configuration; deliberately deleting a required item makes the service refuse to start, with an understandable error.

## Common Pitfalls

- Configuration scattered everywhere reading environment variables: the same variable parsed in multiple places with inconsistent defaults; when you change configuration and miss one place, behavior drifts. Read it only once, in `from_env`.
- Bad configuration silently falling back to a default: if a misspelled `AGENT_ORCHESTRATOR` quietly reverts to manual, the problem gets hidden until it is hardest to track down. Throw an error directly for unknown values.
- Writing secrets into code or committing `.env` to Git: secrets live only in the local environment; `.env` goes in `.gitignore`, and the image build context must exclude it too (Section 06).
- Printing the whole configuration object for debugging: if the repr contains a secret, it ends up in the logs. Sensitive fields do not go into repr by default.
- Writing business logic in routes and assembling SQL in business logic: convenient in the short term, but in the long term no layer can be tested. Put code according to the dependency direction.
- A global singleton app that cannot be injected: tests are forced to connect to real dependencies. A factory function plus optional-parameter injection is the standard solution.

## Deepening: Configuration and Environment Management

Configuration is the contract between the application and its deployment environment: the same code and image behave differently per environment purely through configuration. Three rules: **separate config from code**, **validate everything at startup**, **never persist or log secrets**.

| Source | Purpose | Priority |
|---|---|---|
| Code defaults | Local-run fallback | Lowest |
| `.env` file | Local overrides | Medium |
| Process environment | Container/CI injection | High |
| Secret manager | Production secret rotation | Highest (injected as env vars) |

Spring parallel: `application.yml` + profiles ≈ defaults + `.env`; environment overrides ≈ process env; `@ConfigurationProperties` startup validation ≈ `Settings.__post_init__`. Python has no profiles — do not branch business logic on `if env == "prod"`.

### Tasks

1. List every environment variable (name, type, default, required?, secret?) and reconcile it against `Settings` fields; any variable outside the list is a bug.
2. Add boundary validation per field: port range, URL shape, positive timeouts, enum allowlists; errors name the field (secrets: name only, never the value).
3. Classify config: startup-fixed, runtime-tunable (state whether restart is needed), secrets.
4. Test three bad configs (missing required, wrong type, out of range) all failing startup; secret `repr`/logs contain no plaintext.

### Acceptance

- [ ] Variable list matches `Settings` one-to-one, no reads outside the list;
- [ ] Three bad configs fail startup with named errors;
- [ ] Switching env vars alone moves mock→real model and relocates the database;
- [ ] No real secrets in the repo; `.env` is gitignored.

<details class="fold-quote"><summary>Supplement: why production secrets do not live in config files</summary>

Config files end up in images, backups and screenshots. Environment variables are injected by the platform and rotated there; a secret manager (Vault, cloud KMS) goes further with dynamic delivery. Either way, code contains variable names only, never values.

</details>
