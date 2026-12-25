# 阶段 0-15：虚拟环境与包管理（清单 0.10）

02-复习版。01-学习版见 `../详细版/15-venv.md`。配套代码：`examples/stage0/15_venv.py`（检查当前环境）。

- **虚拟环境给每个项目隔离一份 Python 和依赖**，项目 A 要旧版、项目 B 要新版互不打架，系统 Python 保持干净。
- 创建：`python -m venv .venv`；激活 Windows `.venv\Scripts\activate`，macOS/Linux `source .venv/bin/activate`；退出 `deactivate`。
- IDE 里选解释器指向 .venv，终端激活只是让命令行 python/pip 指向它，两者要对齐。
- 装包：`pip install fastapi`；导出依赖 `pip freeze > requirements.txt`；按清单装 `pip install -r requirements.txt`。
- 现代工具 uv：`uv venv`、`uv add fastapi`、`uv sync`，用 pyproject.toml + uv.lock 锁版本，快且可复现。
- pyproject.toml 声明项目元数据和依赖，锁文件记录精确版本，提交锁文件保证别人装出一样的环境。
- .venv 不进 Git（.gitignore 排除），靠依赖清单重建。
- 项目对照：本地 .venv 是 Python 3.13.18，openidea 解释器指它；以后部署用 uv sync 复现。

## 自测题

1. 为什么每个项目一个虚拟环境？
2. .venv 为什么不提交 Git？
3. requirements.txt 和锁文件区别？

<details><summary>答案</summary>

1. 隔离依赖版本，互不冲突，系统保持干净。
2. 体积大且与机器绑定，靠清单重建即可。
3. 前者常是范围声明，后者锁精确版本保证复现。

</details>
