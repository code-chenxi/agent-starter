# FastAPI 技能安装与排障（Windows / uv）

- 记录日期：2026-12-07
- 适用环境：Windows、PowerShell、uv 项目。
- 本次项目：`D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`。
- 结果：通过 `uvx library-skills --copy` 成功复制 FastAPI 技能，`Test-Path` 验证返回 `True`。
- 截图来源：本次实际操作的五张终端截图，已保存为本地附件。

## 一、这一步安装什么

FastAPI 官方提供随 Python 包分发的 AI Agent 技能；安装 FastAPI 后，可以使用 Library Skills 将技能安装到项目中的目标目录。

本次安装目标是：

```text
ai-lab/
└── .agents/
    └── skills/
        ├── fastapi/
        │   └── SKILL.md
        └── library-skills/
```

`fastapi` 是 FastAPI 技能；`library-skills` 是 Library Skills 工具本身的技能说明。应分别确认它们的安装结果。

官方依据：[FastAPI — AI Agent 技能](https://fastapi.tiangolo.com/zh/tutorial/#ai-agent-skills)。本地正文见：[FastAPI 官方教程 - 用户指南](../01-guides/01-FastAPI官方教程-用户指南.md)。

## 二、直接复用的操作步骤

本次项目中已经安装 FastAPI，Library Skills 在 `.venv` 中识别到了对应技能。进入项目目录后，使用复制模式：

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uvx library-skills --copy
```

1. 在技能列表中，按空格选中 `fastapi`，再按回车。
2. 在安装位置列表中，保持 `Agents (.agents/skills)` 选中，再按回车。
3. 如果询问是否复制 `Library Skills tool skill`，可以保持选中并回车，安装工具本身的使用说明。
4. 等待出现安装结果，并返回 `PS ...>` 提示符。
5. 执行文件检查：

```powershell
Test-Path .\.agents\skills\fastapi\SKILL.md
```

返回 `True`，表示目标技能文件存在。本次还同时出现了 `Copied: fastapi` 和 `Installed 1 skill target(s).`，作为安装完成的证据。

`--copy` 用于复制技能文件，适用于本次无法创建符号链接的环境。参考：[Library Skills 官方使用说明](https://library-skills.io/use/)。

## 三、本次完整操作与截图

### 1. 首次运行并选择 FastAPI 技能

最初执行：

```powershell
uvx library-skills
```

工具识别到项目根目录、`.venv` 和其中的 FastAPI 技能。在 `Select skills to install` 界面，按空格勾选 `fastapi`，再按回车。

`Filter:` 是筛选输入框；本次只有一个技能选项，可以留空。

![步骤1：发现并选择 FastAPI 技能](../images/02-fastapi-01-选择技能.png)

### 2. 选择安装位置

在 `Select installation targets` 界面，保持 `Agents (.agents/skills)` 选中，按回车确认。

截图中 `Claude Code (.claude/skills)` 未选中；需要此目标时，可以用方向键移动并按空格选中。

![步骤2：选择 Agents 安装位置](../images/02-fastapi-02-选择安装位置.png)

### 3. 遇到 Windows 符号链接权限错误

首次安装输出了以下关键信息：

```text
Skipped: fastapi: Could not create symlink: [WinError 1314] 客户端没有所需的特权。
Use --copy if your system does not support symlinks.
```

这里 `Skipped: fastapi` 表示 FastAPI 技能被跳过，原因是当前进程缺少创建符号链接的权限。此时应改用 `--copy`。

截图底部的 `Copy Library Skills tool skill` 是另一个询问，用于复制工具本身的技能说明。

![步骤3：创建符号链接时权限不足，FastAPI 技能被跳过](../images/02-fastapi-03-符号链接权限报错.png)

### 4. 分清工具技能与 FastAPI 技能的结果

随后终端输出：

```text
Copied: library-skills (universal) -> .agents\skills\library-skills
```

这只说明 `library-skills` 工具技能已复制完成。上面的 `Skipped: fastapi` 仍然有效，FastAPI 技能还需要重新安装。

![步骤4：工具技能已复制，FastAPI 技能仍未安装成功](../images/02-fastapi-04-工具技能复制完成.png)

### 5. 改用复制模式并验证成功

回到 PowerShell 后执行：

```powershell
uvx library-skills --copy
```

重新选中 `fastapi` 与 `Agents (.agents/skills)`，安装输出：

```text
Copied: fastapi (fastapi) -> .agents\skills\fastapi
Installed 1 skill target(s).
```

随后执行：

```powershell
Test-Path .\.agents\skills\fastapi\SKILL.md
```

本次输出：

```text
True
```

![步骤5：复制模式安装成功，技能文件存在性检查返回 True](../images/02-fastapi-05-复制模式安装与验证.png)

## 四、结果判断速查

| 终端信息 | 本次含义 | 下一步 |
| --- | --- | --- |
| `new` | 工具发现尚待安装的技能 | 选择技能与安装目标 |
| `Skipped: fastapi` | FastAPI 技能未完成安装 | 查看原因，本次改用 `--copy` |
| `Copied: library-skills` | 工具本身的技能说明已复制 | 继续确认 FastAPI 的安装结果 |
| `Copied: fastapi` | FastAPI 技能已复制 | 检查 `SKILL.md` 是否存在 |
| `Test-Path` 返回 `True` | 指定技能文件存在 | 本次文件检查通过 |

## 五、相关文档与官方链接

- [本地：uv 安装与更新](01-uv安装与更新-Windows-20261207.md)
- [本地：FastAPI 官方教程 - 用户指南](../01-guides/01-FastAPI官方教程-用户指南.md)
- [FastAPI 官方：AI Agent 技能](https://fastapi.tiangolo.com/zh/tutorial/#ai-agent-skills)
- [Library Skills 官方网站](https://library-skills.io/)
- [Library Skills 官方使用说明（含复制模式）](https://library-skills.io/use/)
