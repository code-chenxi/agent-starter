# 阶段0 Python 学习 · 15：虚拟环境与包管理（清单 0.10）

参考：《流畅的 Python》无对应主题，本篇参考 Python 官方文档（`venv` 模块说明与打包指南）及 uv 官方文档。配套代码：`python-lab/15-venv/main.py`（检查当前环境）。讲解与例子均为原创表述，不照抄原文。

## 本节目标

- 说清虚拟环境的原理：它到底隔离了什么、靠什么生效。
- 会用 venv 建环境、激活、装包、导出与复现。
- 会用 uv 管理项目：建环境、加依赖、同步、运行。
- 理解 pyproject.toml 的依赖声明与依赖组，以及锁文件的作用。

## 为什么隔离

不同项目依赖版本不同：老项目要 pydantic 1.x、新项目要 2.x，全装进系统 Python 必然打架。**虚拟环境给每个项目一份独立的包目录**，项目之间互不影响，删项目删文件夹即可。

## venv 原理

虚拟环境不是复制一整套 Python，而是一个目录，核心就三样东西：

- `pyvenv.cfg`：记录这个环境基于哪个基础 Python（`home` 指向它）、是否包含系统包（`include-system-site-packages`，默认 false 即完全隔离）。
- 自己的 `site-packages`：pip 装的包都进这里，与系统、其他项目互不干扰。
- `bin/`（Windows 是 `Scripts/`）里的 `python`、`pip` 启动器：运行时解释器发现自己身处虚拟环境，就把包搜索路径指向环境的 site-packages。

运行时怎么判断在不在虚拟环境里：`sys.prefix`（当前环境前缀）与 `sys.base_prefix`（基础 Python 前缀）不相等即在虚拟环境中，`sys.executable` 则是当前解释器的真实路径。配套代码就是查这几个值。

**激活（activate）只是改当前终端的 PATH**，让敲 `python`/`pip` 时先找到环境里的那份，并显示 `(.venv)` 前缀；它不改变 Python 本身。不激活也可以直接用全路径 `.venv/bin/python main.py` 运行，效果一样——很多脚本和 IDE 就是这么做的。理解这点，「激活了却还是用的系统包」之类问题就好排查了：先查 `which python`（Windows `where python`）和 `sys.executable`。

## venv 基本操作

```bash
python -m venv .venv                 # 在项目根创建
.venv\Scripts\activate               # Windows 激活
source .venv/bin/activate            # macOS/Linux 激活
pip install fastapi uvicorn          # 装包进当前环境
pip freeze > requirements.txt        # 导出精确版本清单
pip install -r requirements.txt      # 按清单复现
deactivate                           # 退出
```

激活后命令行前缀显示 (.venv)。IDE 里要把解释器选到 .venv 的 python，终端激活和 IDE 解释器是两件事，必须对齐，否则出现「终端能跑 IDE 报错」或反过来。

## uv 与 pyproject.toml

现代工具 uv 把建环境、装包、锁版本合一，速度快且一条命令管到底：

```bash
uv venv                       # 建 .venv（uv add/run 也会自动建）
uv add fastapi                # 装包并写入 pyproject.toml、更新 uv.lock
uv add --dev pytest           # 加到开发依赖组（见下）
uv sync                       # 按锁文件复现环境
uv run python main.py         # 在环境里运行（自动同步后执行）
uv remove fastapi             # 移除依赖并更新锁文件
```

pyproject.toml 是项目的声明文件，核心几段：

```toml
[project]
name = "agent-starter"
requires-python = ">=3.12"        # 声明 Python 版本范围
dependencies = [
    "fastapi>=0.115",             # 运行时依赖：版本范围
]

[dependency-groups]
dev = [
    "pytest>=8",                  # 开发依赖组：只在开发/测试时需要
]
```

- `dependencies` 是运行项目必需的包，写的是**版本范围**（允许的区间），表达「我需要什么」。
- `[dependency-groups]` 是依赖组：`dev` 组放测试、格式化等只在开发时用的工具，不该跟着生产部署走。`uv add --dev` 加进 dev 组，`uv sync` 默认装 dev 组，部署时 `uv sync --no-dev` 只装运行时依赖。还可以自定义组（如 `docs`），按需 `--group docs` 安装。
- `requires-python` 声明版本范围，避免在旧 Python 上装新包才报错，也让 uv 选对兼容的包版本。

## 锁文件：把范围钉成精确版本

声明写范围，实际装哪一版由解析器决定——不同时间、不同机器解析结果可能不同，「我这能跑」就是这么来的。**锁文件（uv.lock）记录解析出的全部精确版本（含传递依赖）**，`uv sync` 严格按它装，任何机器装出的环境一模一样。

- **锁文件提交 Git**：它是环境可复现的保证，改依赖时声明与锁文件一起提交。
- **.venv 不提交**：体积大、含机器相关路径，靠锁文件重建即可，加进 .gitignore。
- 老方式 requirements.txt：`pip freeze` 导出的是精确版本，但没有依赖关系信息（分不清哪个是直接依赖、哪个是被带进来的），也没有版本范围声明。维护老项目会遇到，新项目用 pyproject + 锁文件。

## 习惯

- .venv 加进 .gitignore，不提交；
- 新依赖用工具添加（`uv add`）并提交清单/锁文件变更，别手动 pip install 完就不管；
- Python 版本也声明（requires-python），避免在旧版本上装新包报错；
- 换机器流程：克隆仓库 → uv sync（或建 venv + pip install -r）→ 跑测试；
- 排查环境问题先看三样：`sys.executable`、`sys.prefix` vs `sys.base_prefix`、`pip list` 装在哪。

## 动手练习

打开 `python-lab/15-venv/main.py`，先用当前解释器跑，再换一种方式跑，对比输出：

1. 直接 `python python-lab/15-venv/main.py` 与用某个 .venv 的 python 全路径运行，看「是否在虚拟环境」和解释器路径怎么变。
2. 在临时目录 `python -m venv demo-venv`，打开里面的 `pyvenv.cfg` 看 `home` 指向哪，再删掉整个目录。
3. 在临时目录 `uv init` 一个新项目，`uv add requests` 后看 pyproject.toml 与 uv.lock 各多了什么；再 `uv add --dev pytest` 看依赖组怎么写。
4. 删掉该项目的 .venv，`uv sync` 重建，验证包还在——体会「环境可重建、锁文件才是资产」。

## 常见坑

- **终端激活了、IDE 没对齐**：解释器没选到 .venv，出现「终端能跑 IDE 报错」或反过来。
- **pip 装到系统里**：没激活就 pip install，包进了系统 Python，项目里 import 不到。装前先确认 `which pip` 或用 `python -m pip` 绑定当前解释器。
- **只改 pyproject 不更新锁文件**（或反过来）：`uv sync` 按锁文件装，手改声明后要跑 `uv lock`/`uv sync` 让两者一致，并一起提交。
- **把 .venv 提交 Git**：仓库臃肿且换机器不能用；提交的是 pyproject.toml + uv.lock。
- **开发依赖混进运行时依赖**：pytest 之类跟着上生产，镜像变大、攻击面变大；用依赖组分开。
- **多个 Python 版本混用**：建 venv 的 python 版本决定环境版本，建错了删掉重建，别在旧环境里硬升级。

## 项目对照

本地 D:\Dev\agent-starter 的 .venv 是 Python 3.13.18，openidea 解释器指向它。以后部署服务器就是 uv sync 复现同一环境，本地能跑线上就能跑。

## 小结

虚拟环境靠 `pyvenv.cfg` + 独立 site-packages 隔离包，激活只是改 PATH；`sys.prefix` 与 `sys.base_prefix` 判断是否在环境中。uv 用 pyproject.toml 声明依赖范围与依赖组（dev 等），uv.lock 钉死精确版本保证可复现；锁文件提交、.venv 不提交，环境随时可重建。

## 本章自检

1. 终端激活了 venv，IDE 还报错找不到包，可能是什么没对齐？
2. 锁文件为什么要提交、.venv 为什么不提交？
3. 换一台机器复现项目环境的步骤？
4. 激活虚拟环境到底改变了什么？不激活能用环境里的 Python 吗？
5. 依赖组（如 dev）解决什么问题？部署时怎么只装运行时依赖？

<details><summary>答案</summary>

1. IDE 解释器没选到 .venv 的 python。
2. 锁文件小且保证版本一致；.venv 大且与机器绑定，靠清单重建。
3. 克隆、uv sync 或建 venv 装清单、跑测试验证。
4. 只改当前终端 PATH 让 python/pip 指向环境；不激活用全路径 `.venv/bin/python` 一样能跑。
5. 把测试等开发工具与运行时依赖分开；部署用 `uv sync --no-dev`。

</details>
