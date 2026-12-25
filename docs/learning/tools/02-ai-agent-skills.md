# 02 安装 AI Agent 技能

FastAPI 为 AI coding agent 提供了一个官方 skill。它随包一起提供，因此它的指导会与你项目中安装的 FastAPI 版本保持一致，并在你更新 FastAPI 时随之更新。

先建一个独立项目、装好 FastAPI，再用 [Library Skills](https://library-skills.io/) 安装该 skill：

```powershell
uv init ai-lab --bare
cd ai-lab
uv add "fastapi[standard]"
uvx library-skills --copy
```

## Windows 实际流程

独立项目流程如下（建在别的 uv 项目里面时，`pyproject.toml` 里加空 workspace 声明，技能才会装进项目自己的 `.agents`）：

![](assets/02-skills-0-independent.png)

`uv add` 会创建 `.venv` 并装好 FastAPI，技能从 `.venv` 里拷出来。没装 FastAPI 会报 `Target Python environment not found`。

运行 `uvx library-skills --copy` 后交互式选择：

1. 空格选中 `fastapi`，回车确认。

![](assets/02-skills-1-select.png)

2. 安装目标选 `Agents (.agents/skills)`，回车确认。

![](assets/02-skills-2-target.png)

3. 询问是否复制 Library Skills 工具技能，选 `Copy Library Skills tool skill`，回车确认。

![](assets/02-skills-3-copy-tool.png)

4. 完成，输出 `Copied: fastapi (fastapi) -> .agents\skills\fastapi`。

![](assets/02-skills-4-done.png)

## 为什么加 `--copy`

不加 `--copy` 默认建符号链接，Windows 上容易报权限错误：

![](assets/02-skills-6-copy.png)

## 验证装好了没有

在项目目录（这里是 `ai-lab`）运行：

```powershell
Test-Path .agents\skills\fastapi\SKILL.md
```

![](assets/02-skills-5-verify.png)

返回 `True` 说明技能文件已经在项目里，才算装好；返回 `False` 就是没装上，回到上面检查 `uv add` 和 `--copy`。注意分清两个 `Copied`：

- `Copied: library-skills`：只是工具本身的技能说明复制好了，不代表 FastAPI 技能装好了。
- `Copied: fastapi (fastapi) -> .agents\skills\fastapi` 加 `Installed 1 skill target(s).`：FastAPI 技能装好了。

## 装完后的文件目录

```text
ai-lab/                      # uv 管理的 Python 项目
├── .agents/                 # AI 编程技能说明
│   └── skills/              # 技能目录
│       ├── fastapi/         # FastAPI 技能
│       │   └── SKILL.md     # 技能说明文件
│       └── library-skills/  # Library Skills 工具技能
├── .venv/                   # 项目 Python 环境
├── pyproject.toml           # 项目配置和依赖声明
└── uv.lock                  # 依赖版本锁定文件
```

## 结果判断速查

| 终端信息 | 含义 | 下一步 |
| --- | --- | --- |
| `new` | 发现尚待安装的技能 | 选技能与安装目标 |
| `Target Python environment not found` | 没装 FastAPI，没有 `.venv` | 先 `uv add "fastapi[standard]"` 再重跑 |
| `Skipped: fastapi` | FastAPI 技能未装上 | 看原因，符号链接权限就加 `--copy` |
| `Copied: library-skills` | 工具技能已复制 | 继续确认 FastAPI 的结果 |
| `Copied: fastapi` | FastAPI 技能已复制 | `Test-Path` 检查 `SKILL.md` |
| `Test-Path` 返回 `True` | 技能文件存在 | 安装完成 |

技能列表里的 `Filter:` 是筛选框，只有一个技能时留空即可。安装目标除了 `Agents (.agents/skills)` 还有 `Claude Code (.claude/skills)`，需要时方向键移动、空格选中。
