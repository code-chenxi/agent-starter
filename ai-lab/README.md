# ai-lab

FastAPI 学习练习项目（独立 uv 项目）。这里把学习文档里提到的代码逐节实现成可运行的示例，循序渐进地学：每节一个文件夹、一个 `main.py`，代码带改写注释（用自己的话解释每段在干什么）。

## 结构

```text
ai-lab/
├── pyproject.toml          # 项目配置（独立项目：空 workspace，不被上级收编）
├── uv.lock                 # 锁定依赖版本
├── .agents/skills/         # FastAPI 官方 AI Agent 技能
├── stage1/                 # 阶段1 教程-用户指南：52 节已实现
│   ├── 00-async/main.py
│   ├── 00-tutorial/main.py
│   ├── 01-first-steps/main.py
│   ├── 02-path-params/main.py
│   └── …（到 50-debugging）
├── stage2/                 # 阶段2：规划中，学到时按同样方式逐节实现
└── stage3/                 # 阶段3：规划中，学到时按同样方式逐节实现
```

## 约定

- 文件夹名与文档一一对应：`stage1/01-first-steps/main.py` 对应文档「阶段1 01-first-steps」。
- 文档里冲突的替代写法（同一接口的几种写法）用不同路由/函数名共存在同一个 `main.py` 里，可以对照着看；纯片段补全成可运行代码。
- 缺第三方依赖时（如 JWT、SQLModel）先用标准库实现并在注释里说明，不为练习乱加依赖。
- 阶段2、阶段3 学到哪节就实现哪节，目录和命名沿用阶段1 的方式。

## 运行

在 `ai-lab` 目录下，先同步依赖（首次）：

```powershell
uv sync
```

运行某一节（以第一步为例）：

```powershell
uv run fastapi dev stage1/01-first-steps/main.py
```

然后打开 http://127.0.0.1:8000/docs 试接口。换一节就换路径，如 `stage1/02-path-params/main.py`。
