# Agent Starter

一个用 FastAPI 写的单 Agent 应用骨架，按 12 周计划持续演进。当前工程代码处于第 1 周 mock 模型阶段：不需要 API Key，不需要 GPU，先把接口、工具调用和校验打牢，再接真实模型。

## 进度怎么看

工程实现与学习资料是两条独立进度线，材料生成量不代表工程进度，也不代表个人已经学会。

### 工程代码进度（第 1 周：mock 阶段）

- `GET /health` 健康检查，`POST /agent` 接收文本、调用工具、返回结果
- mock 模型根据输入决定调哪个工具：`calc 12*8+5` 走计算器，`todo 明天下午3点开会` 生成待办
- 请求输入、模型输出、工具参数三层校验，非法情况返回 HTTP 422 + `detail`，不伪装成功；工具执行异常只返回稳定错误码和面向用户的提示
- 14 个 pytest 测试覆盖正常路径与边界情况，全部通过
- 下一步（第 2 周）：接入真实模型 API，支持 Tool Calling 与流式输出

### 学习材料进度

- 阶段 1–4 的学习材料（提炼版、详细版与示例代码）已生成并合并到仓库
- `docs/learning/fastapi-prerequisites.md` 总清单的勾选状态未改动，仍只代表个人实际学习进度
- 材料已生成、已合并不等于已经学会；完成学习并通过验收后，才在总清单中打勾

## 文件

- `app.py`：FastAPI 接口层。请求校验、模型输出结构校验、工具分发、安全错误处理与服务端异常日志
- `agent_tools.py`：mock 模型 + `calculator` / `make_todo` 两个工具（只用标准库）
- `tests/test_app.py`：14 个接口测试，含 monkeypatch 模拟的坏模型输出与工具异常
- `docs/weekly/`：每周任务清单；`docs/roadmap/`：12 周计划与评审文档
- `docs/learning/`：学习总清单与分阶段笔记；`examples/`：配套自学示例代码（按阶段分子文件夹）

## 环境安装（Windows）

需要 Python 3.11+。在项目根目录：

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

依赖声明在 `pyproject.toml`：运行时 `fastapi`、`uvicorn`、`pydantic>=2`，开发依赖 `pytest`、`httpx`。

## 启动

```powershell
.venv\Scripts\python.exe -m uvicorn app:app --reload
```

打开 `http://localhost:8000/docs` 可以在页面里直接试接口。也可以用命令行：

```powershell
curl -X POST localhost:8000/agent -H "content-type: application/json" -d "{\"text\": \"calc 12*8+5\"}"
# {"tool":"calculator","args":{"expr":"12*8+5"},"result":"101"}
```

## 运行测试

```powershell
.venv\Scripts\python.exe -m pytest -v
```

预期 `14 passed`。在 IDE 里也可以用全量 pytest 运行配置一键运行。

## 工作原理

1. 模型（当前是 mock）只负责决定调哪个工具、传什么参数，返回结构化结果。第 2 周接真实模型时替换这一步，接口不用改。
2. 模型输出先过结构校验（`ToolCall`），工具名再查白名单——模型输出永远不能盲信。
3. 工具由应用代码执行。执行失败、参数错误、未知工具都返回 422 明确错误，不返回伪装成成功的 200；工具执行异常不会把原始异常文本暴露给客户端，而是记录到服务端日志。

## 第 1 周改动记录

- 测试从顶层断言迁移到 pytest，统一放在 `tests/` 下
- 纯空白输入被拒绝并返回 422
- 计算器拒绝 bool、非有限值和溢出结果
- 工具失败从 HTTP 200 兜底文案改为 422 + `detail`
- 工具异常响应改为稳定错误码和面向用户的提示，原始异常由服务端 `logging` 记录
- 新增模型输出结构校验，未知工具返回 422
- 补齐缺参数、参数类型错误等边界测试
- README 区分工程代码进度与学习材料进度
