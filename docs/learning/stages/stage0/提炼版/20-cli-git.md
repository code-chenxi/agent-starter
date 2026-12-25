# 阶段 0-20：命令行与 Git 基础（清单 0.15）

02-复习版。01-学习版见 `../详细版/20-cli-git.md`。配套代码：`examples/stage0/20_cli_git.py`（打印速查，不执行 git）。

- 命令行三要素：当前目录 `pwd`（Windows `cd`）、列文件 `ls`/`dir`、切目录 `cd 路径`，`..` 上一级。
- 路径分绝对（从盘符/根开始）和相对（从当前目录算）；引号包带空格路径。
- 管道 `|` 把前命令输出喂给后命令，重定向 `>` 写文件、`>>` 追加。
- 环境变量：`echo $PATH`（Windows `echo %PATH%`），程序找命令和读配置靠它，.env 是项目级配置。
- Git 三区：工作区改文件、`git add` 进暂存区、`git commit` 进仓库；`git status` 随时看状态。
- 日常流程：`git pull` 同步、`git add .`、`git commit -m "说明"`、`git push` 推送；分支 `git branch`/`git switch -c 名`。
- 看历史 `git log --oneline`，看改动 `git diff`，撤销未提交改动 `git restore 文件`。
- 项目对照：你本地只点 Pull 同步，推送由晨曦走 Issue+PR；懂概念是为了看懂状态和报错。

## 自测题

1. Git 三区是哪三区？add 和 commit 区别？
2. 绝对路径和相对路径区别？
3. pull 和 push 方向？

<details><summary>答案</summary>

1. 工作区、暂存区、仓库。add 挑选要提交的改动，commit 正式存档。
2. 绝对从根开始完整定位，相对从当前目录算。
3. pull 从远程拉到本地，push 把本地推到远程。

</details>
