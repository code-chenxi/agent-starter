# ai-lab：学 FastAPI 只用 ai-lab

FastAPI 学习练习项目（独立 uv 项目）。这里把学习文档里提到的代码逐节实现成可运行的示例，循序渐进地学：每节一个文件夹、一个 `main.py`，代码带改写注释（用自己的话解释每段在干什么，不抄文档原文）。

学的时候对照着看：先看文档那一节，再打开对应的 `main.py` 跑一遍、改一改。文档里讲的写法在代码里都能找到，注释会说明为什么这么写、和 Spring 里对应的概念是什么。

## 结构

```text
ai-lab/
├── pyproject.toml          # 项目配置（独立项目：空 workspace，不被上级收编）
├── uv.lock                 # 锁定依赖版本
├── .agents/skills/         # FastAPI 官方 AI Agent 技能（library-skills 装的）
├── tutorial/                 # 教程-用户指南：53 节已实现（含 Python 类型提示简介、并发 async / await）
│   ├── 00-async/main.py            # async/await 基础
│   ├── 00-tutorial/main.py         # 教程总览的示例
│   ├── 01-first-steps/main.py      # 第一个接口
│   ├── 02-path-params/main.py      # 路径参数
│   └── …（到 50-debugging）
├── advanced/                 # 高级用户指南：39 节已实现
│   ├── 00-advanced/main.py         # 高级指南总览
│   ├── 01-stream-data/main.py      # 流式数据
│   ├── 02-path-operation-advanced-configuration/main.py
│   └── …（到 38-ai-development）
├── deploy/                 # 部署：9 节
└── howto/                  # 如何操作 - 诀窍：8 节
```

## 约定

- **一一对应**：文件夹名与文档同名。`tutorial/01-first-steps/main.py` 对应教程-用户指南文档 01-first-steps，`advanced/20-websockets/main.py` 对应高级用户指南文档 20-websockets，找代码不用猜。
- **改写注释**：每段代码都有中文注释，用自己的话解释目的和原理，方便对照 Java/Spring 的心智模型理解（比如装饰器 ≈ `@GetMapping`、依赖注入 ≈ Spring 的 DI）。
- **替代写法共存**：文档里同一接口的几种写法（比如 async 版和普通 def 版）冲突时，用不同路由/函数名放在同一个 `main.py` 里，可以对照着看，不用反复改文件。
- **片段补全**：文档里的纯代码片段补全成能直接跑的完整应用，缺的导入、模型、假数据都补上并注释说明是演示数据。
- **不乱加依赖**：缺第三方依赖时（如 JWT、SQLModel、jinja2、opentelemetry）先用标准库或手写最小实现，并在注释里说明真实项目该装什么包、怎么换。练习项目只依赖 `fastapi[standard]`。
- **工具类文档**：FastAPI CLI、编辑器支持、使用 AI 开发这类以命令和说明为主的文档，示例 app 照常实现，命令写在文件头 docstring 和注释里。
- **测试类文档**：被测 app 和测试函数都写在同一个 `main.py` 里，注释说明怎么跑。
- 部署（deploy/）与诀窍（howto/）同理，目录和命名沿用教程与高级指南的方式。

## 运行

在 `ai-lab` 目录下，先同步依赖（首次，或依赖变更后）：

```powershell
uv sync
```

运行某一节（以第一步为例）。**必须带上那节 `main.py` 的路径**：`ai-lab` 根目录没有默认的 `main.py`，只敲 `uv run fastapi dev` 会报 `Could not find a default file to run`：

```powershell
uv run fastapi dev tutorial/01-first-steps/main.py
```

然后打开 http://127.0.0.1:8000/docs 试接口。换一节就换路径，如高级用户指南的 WebSocket：

```powershell
uv run fastapi dev advanced/20-websockets/main.py
```

说明：

- `fastapi dev` 是开发模式，改代码自动重载；正式部署用 `fastapi run`（部署阶段会讲）。
- 每节的 `main.py` 顶部第一行注释就是本节的运行命令，复制即可。
- 终端里若激活了上级目录（agent-starter 根目录）的 `.venv`，uv 会警告 `VIRTUAL_ENV=... does not match the project environment path`。警告无害（uv 会改用 ai-lab 自己的 `.venv`），想消掉先执行 `deactivate` 再跑。
- 端口被占用时加 `--port 8001` 换一个。
- 某些节（如流式、WebSocket、回调）在 `/docs` 里试不全，注释里会说明怎么验证（curl、浏览器、测试函数等）。
