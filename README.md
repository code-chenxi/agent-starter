# Agent Starter

一个按 12 周路线持续演进的 FastAPI 单 Agent 工程。当前完成第 2 周：应用已经抽成正式 `app/` 包，支持 Mock / OpenAI 兼容模型切换、结构化模型输出校验和类型化工具 Schema；默认模式完全离线，测试不需要 API Key。

## 当前能力

- `GET /health`：返回健康状态、当前有效模型模式和已注册工具名，不泄露配置值
- `POST /agent`：校验输入、调用模型、执行 `calculator` / `make_todo` 工具并返回结果
- 模型后端：`mock`、`real`、`auto` 三种模式，缺失 Key 时自动回退 `mock`
- 可靠性：模型响应、工具调用、参数和未知工具均经过 Pydantic / 注册表校验
- 错误映射：超时、限流/暂时不可用、非法模型输出和工具错误返回稳定 HTTP 状态码与错误码
- 测试：53 个 pytest 用例，使用注入的假客户端和 HTTP transport，不访问真实模型

## 目录结构

```text
app/
  main.py                 FastAPI 接口与依赖装配
  core/config.py          环境变量配置与模式回退
  core/errors.py          稳定 API 错误映射
  models/                 模型接口、Mock、OpenAI 兼容客户端与工厂
  tools/                  内置工具、类型化注册表与 Schema
tests/                    离线 pytest 测试
docs/roadmap/             12 周执行计划
docs/weekly/              每周任务、实现与验收记录
docs/learning/            学习资料（独立于工程进度）
examples/                 自学示例，不属于应用实现
```

## 环境与安装

需要 Python 3.11+。

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Windows 将解释器路径替换为 `.venv\Scripts\python.exe`。

## 配置

默认 `AGENT_MODEL_MODE=auto`，不配置 Key 时自动使用 Mock，适合本地开发和测试。

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `AGENT_MODEL_MODE` | `auto` | `auto`、`mock`、`real` |
| `AGENT_MODEL_API_KEY` | 无 | 仅从运行环境读取，不写入仓库或响应 |
| `AGENT_MODEL_BASE_URL` | `https://open.cdn01.cn/v1` | OpenAI 兼容接口地址 |
| `AGENT_MODEL_NAME` | `deepseek-v4.1-flash-1214` | 模型名称 |
| `AGENT_MODEL_TIMEOUT_SECONDS` | `30` | 单次模型请求超时秒数 |
| `AGENT_AGENT_MAX_STEPS` | `6` | 后续 Agent Loop 的最大步数 |

`auto` 在存在 Key 时选择真实模型；`real` 缺少 Key 时仍自动回退 Mock；`mock` 始终离线。`/health` 只返回最终生效的模式。

## 启动

离线启动：

```bash
.venv/bin/python -m uvicorn app:app --reload
```

接入真实模型时在本地 shell 中设置环境变量：

```bash
AGENT_MODEL_MODE=real AGENT_MODEL_API_KEY="<your-key>" \
.venv/bin/python -m uvicorn app:app --reload
```

打开 `http://127.0.0.1:8000/docs` 可查看交互式 API 文档。

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'
```

## 测试

```bash
.venv/bin/python -m pytest -q
```

当前预期：`53 passed`。测试不会读取真实 Key，也不会访问模型供应商。

## 请求链路

1. FastAPI 校验并规范化用户输入。
2. `build_model_client` 根据配置创建 Mock 或 OpenAI 兼容客户端。
3. 客户端返回经过 Pydantic 校验的 `ModelResponse`；工具定义由注册表生成 JSON Schema。
4. 应用只执行注册表中的工具，执行前再次校验工具参数。
5. 模型或工具异常映射为稳定错误；原始上游信息和异常细节不返回客户端。

## 进度

- 第 1 周：修复输入/工具边界，迁移 pytest 基础。
- 第 2 周：应用包化、模型抽象与真实接口、结构化校验、注册表、离线测试。
- 第 3–12 周：按 [12 周执行计划](docs/roadmap/03-python_agent_12_week_execution_plan.md) 继续实现。

每周验收、实现说明和验证命令见 `docs/weekly/`；学习资料进度与工程进度保持分开。
