# 阶段 0-15 01-学习版：虚拟环境与包管理（清单 0.10）

02-复习版见 `../提炼版/15-venv.md`。配套代码：`examples/stage0/15_venv.py`（检查当前环境）。讲解均为自写。

## 为什么隔离

不同项目依赖版本不同：老项目要 pydantic 1.x、新项目要 2.x，全装进系统 Python 必然打架。**虚拟环境给每个项目一份独立的 Python 副本和包目录**，激活后 python/pip 都指向它，项目之间互不影响，删项目删文件夹即可。

## venv 基本操作

```bash
python -m venv .venv                 # 在项目根创建
.venv\Scripts\activate              # Windows 激活
source .venv/bin/activate            # macOS/Linux 激活
pip install fastapi uvicorn          # 装包进当前环境
pip freeze > requirements.txt        # 导出精确版本清单
pip install -r requirements.txt      # 按清单复现
deactivate                           # 退出
```

激活后命令行前缀显示 (.venv)。IDE 里要把解释器选到 .venv 的 python，终端激活和 IDE 解释器是两件事，必须对齐，否则出现「终端能跑 IDE 报错」或反过来。

## uv 与 pyproject.toml

现代工具 uv 把建环境、装包、锁版本合一：

```bash
uv venv
uv add fastapi        # 装包并写入 pyproject.toml、更新 uv.lock
uv sync               # 按锁文件复现环境
uv run python main.py # 在环境里运行
```

pyproject.toml 声明项目名、Python 版本、依赖范围；uv.lock 记录解析出的精确版本。**锁文件提交 Git**，别人 uv sync 装出的环境和你一模一样。requirements.txt 是老方式，freeze 导出的是精确版但没有依赖关系信息。

## 习惯

- .venv 加进 .gitignore，不提交；
- 新依赖用工具添加并提交清单/锁文件变更，别手动 pip install 完就不管；
- Python 版本也声明（requires-python），避免在旧版本上装新包报错；
- 换机器流程：克隆仓库 → uv sync（或建 venv + pip install -r）→ 跑测试。

## 项目对照

本地 D:\Dev\agent-starter 的 .venv 是 Python 3.13.18，openidea 解释器指向它。以后部署服务器就是 uv sync 复现同一环境，本地能跑线上就能跑。

## 本章自检

1. 终端激活了 venv，IDE 还报错找不到包，可能是什么没对齐？
2. 锁文件为什么要提交、.venv 为什么不提交？
3. 换一台机器复现项目环境的步骤？

<details><summary>答案</summary>

1. IDE 解释器没选到 .venv 的 python。
2. 锁文件小且保证版本一致；.venv 大且与机器绑定，靠清单重建。
3. 克隆、uv sync 或建 venv 装清单、跑测试验证。

</details>
