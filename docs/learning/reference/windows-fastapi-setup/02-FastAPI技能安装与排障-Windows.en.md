# FastAPI Skill Installation and Troubleshooting (Windows / uv)

- Date recorded: 2026-12-07
- Applicable environment: Windows, PowerShell, uv project.
- Project in this case: `D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`.
- Result: The FastAPI skill was successfully copied via `uvx library-skills --copy`, and `Test-Path` verification returned `True`.
- Screenshot source: Five terminal screenshots from this actual operation, saved as local attachments.

## 1. What This Step Installs

FastAPI officially provides an AI Agent skill distributed with the Python package; after installing FastAPI, you can use Library Skills to install the skill into the target directory in your project.

The install target in this case is:

```text
ai-lab/
└── .agents/
    └── skills/
        ├── fastapi/
        │   └── SKILL.md
        └── library-skills/
```

`fastapi` is the FastAPI skill; `library-skills` is the skill description for the Library Skills tool itself. Their installation results should be confirmed separately.

Official basis: [FastAPI — AI Agent Skills](https://fastapi.tiangolo.com/zh/tutorial/#ai-agent-skills). For the local text, see: [FastAPI Official Tutorial - User Guide](https://fastapi.tiangolo.com/tutorial/).

## 2. Directly Reusable Steps

FastAPI was already installed in this project, and Library Skills recognized the corresponding skill in `.venv`. After entering the project directory, use copy mode:

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uvx library-skills --copy
```

1. In the skill list, press Space to select `fastapi`, then press Enter.
2. In the install-location list, keep `Agents (.agents/skills)` selected, then press Enter.
3. If asked whether to copy the `Library Skills tool skill`, you can keep it selected and press Enter to install the tool's own usage instructions.
4. Wait for the installation result to appear and the `PS ...>` prompt to return.
5. Run the file check:

```powershell
Test-Path .\.agents\skills\fastapi\SKILL.md
```

Returning `True` means the target skill file exists. In this case `Copied: fastapi` and `Installed 1 skill target(s).` also appeared, as evidence that the installation completed.

`--copy` copies the skill files and suits environments like this one where symlinks cannot be created. Reference: [Library Skills official usage instructions](https://library-skills.io/use/).

## 3. The Full Operation and Screenshots

### 1. First Run and Selecting the FastAPI Skill

Initially run:

```powershell
uvx library-skills
```

The tool recognized the project root directory, `.venv`, and the FastAPI skill inside it. On the `Select skills to install` screen, press Space to check `fastapi`, then press Enter.

`Filter:` is a filter input box; with only one skill option this time, it can be left empty.

![Step 1: Discovering and selecting the FastAPI skill](../images/02-fastapi-01-选择技能.png)

### 2. Selecting the Install Location

On the `Select installation targets` screen, keep `Agents (.agents/skills)` selected and press Enter to confirm.

In the screenshot, `Claude Code (.claude/skills)` is not selected; when you need that target, move with the arrow keys and press Space to select it.

![Step 2: Selecting the Agents install location](../images/02-fastapi-02-选择安装位置.png)

### 3. Hitting the Windows Symlink Permission Error

The first installation output the following key information:

```text
Skipped: fastapi: Could not create symlink: [WinError 1314] 客户端没有所需的特权。
Use --copy if your system does not support symlinks.
```

Here `Skipped: fastapi` means the FastAPI skill was skipped because the current process lacked permission to create symlinks. At this point, switch to `--copy`.

The `Copy Library Skills tool skill` at the bottom of the screenshot is a separate prompt, for copying the tool's own skill description.

![Step 3: Insufficient permission when creating a symlink; the FastAPI skill was skipped](../images/02-fastapi-03-符号链接权限报错.png)

### 4. Distinguishing the Tool Skill Result from the FastAPI Skill Result

The terminal then output:

```text
Copied: library-skills (universal) -> .agents\skills\library-skills
```

This only means the `library-skills` tool skill has finished copying. The `Skipped: fastapi` above still stands, and the FastAPI skill still needs to be installed again.

![Step 4: The tool skill has been copied; the FastAPI skill is still not successfully installed](../images/02-fastapi-04-工具技能复制完成.png)

### 5. Switching to Copy Mode and Verifying Success

Back in PowerShell, run:

```powershell
uvx library-skills --copy
```

Select `fastapi` and `Agents (.agents/skills)` again; the installation output:

```text
Copied: fastapi (fastapi) -> .agents\skills\fastapi
Installed 1 skill target(s).
```

Then run:

```powershell
Test-Path .\.agents\skills\fastapi\SKILL.md
```

Output this time:

```text
True
```

![Step 5: Copy-mode installation succeeded; the skill-file existence check returned True](../images/02-fastapi-05-复制模式安装与验证.png)

## 4. Quick Reference for Interpreting Results

| Terminal message | Meaning in this case | Next step |
| --- | --- | --- |
| `new` | The tool found a skill awaiting installation | Select the skill and install target |
| `Skipped: fastapi` | The FastAPI skill did not finish installing | Check the reason; this time, switch to `--copy` |
| `Copied: library-skills` | The tool's own skill description has been copied | Continue and confirm the FastAPI installation result |
| `Copied: fastapi` | The FastAPI skill has been copied | Check whether `SKILL.md` exists |
| `Test-Path` returns `True` | The specified skill file exists | The file check passed this time |

## 5. Related Documents and Official Links

- [Local: uv Installation and Updates](01-uv安装与更新-Windows.en.md)
- [Local: FastAPI Official Tutorial - User Guide](https://fastapi.tiangolo.com/tutorial/)
- [FastAPI official: AI Agent Skills](https://fastapi.tiangolo.com/zh/tutorial/#ai-agent-skills)
- [Library Skills official website](https://library-skills.io/)
- [Library Skills official usage instructions (including copy mode)](https://library-skills.io/use/)
