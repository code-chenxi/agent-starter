# 阶段0 Python 学习 · 20：命令行与 Git 基础（清单 0.15）

> 参考来源：Git 官方文档与《Pro Git》的概念框架；配套代码：`python-lab/20-cli-git/main.py`（打印速查）。本文为原创表述，仅借鉴概念框架，不复制原文。

## 本节目标

- 熟悉终端的目录、路径、管道、重定向等基本操作；
- 理解 Git 三区模型，能独立走完日常提交流程；
- 会用 .gitignore 把不该进仓库的文件挡在外面；
- 遇到状态不对时知道先敲 status、怎么查看和撤销。

## 命令行基础

终端是打字操作电脑的界面。最常用：`pwd` 看当前目录（Windows cmd 用 `cd` 不带参数），`ls`/`dir` 列文件，`cd 路径` 切目录，`cd ..` 回上一级，`mkdir` 建目录。路径分绝对（`D:\Dev\agent-starter` 从盘符开始）和相对（`docs/learning` 从当前目录算），带空格的路径用引号包。

管道 `|` 把前一个命令输出喂给后一个，如 `git log --oneline | head`；重定向 `>` 把输出写进文件覆盖，`>>` 追加。环境变量是系统级键值配置，`echo $PATH`（Windows `echo %PATH%`）看命令搜索路径；项目密钥放 .env 文件不进 Git，程序启动时读入。

## Git 三区模型

```text
工作区（改文件） --git add--> 暂存区（挑选） --git commit--> 仓库（存档）
```

`git status` 随时看三区状态，这是最该先敲的命令。`git add 文件` 把改动放进暂存区，`git add .` 全放；`git commit -m "说明"` 把暂存区存成一个版本。提交说明写清做了什么，项目规范是中文多行、标题带 Issue 编号。

## 日常流：add / commit / push / pull

每天的固定动作就一条链：

```bash
git pull                 # 先拉远程最新，避免基于旧代码改
# ... 改代码、跑测试 ...
git status               # 看改了哪些文件
git diff                 # 逐行确认改动内容
git add <文件>            # 挑选要提交的改动进暂存区
git commit -m "说明"      # 存成一个版本
git push                 # 推到远程
```

要点：开始前先 pull，提交前先 status+diff 确认，add 按文件挑而不是无脑 `git add .`（容易把临时文件、密钥一起带上），commit 说明写清做了什么，最后 push 才算同步到远程——只 commit 不 push，改动只在自己电脑上。

## .gitignore

不是所有文件都该进仓库：虚拟环境、缓存、密钥、系统文件都要挡在外面，靠仓库根目录的 `.gitignore`：

```text
.venv/
__pycache__/
*.pyc
.env
.DS_Store
```

每行一个模式，`/` 结尾表示目录，`*` 是通配。注意两个坑：一是文件已经被 Git 跟踪后再写进 .gitignore 不生效，要先 `git rm --cached 文件` 取消跟踪；二是 .env 这类密钥一旦提交进历史，删掉文件也不够，历史里还在，必须换密钥。所以 .gitignore 要在第一次 add 之前就写好。

## 同步与分支

`git pull` 把远程新提交拉到本地合并，`git push` 把本地提交推到远程。分支是平行版本线：`git switch -c feature` 建并切到新分支，`git switch main` 切回，`git branch` 列分支。项目流程是每任务开分支、提 PR 合并、删分支，远程只留 main 与 dev。

## 查看与撤销

`git log --oneline` 看提交历史一行一条；`git diff` 看未暂存改动，`git diff --staged` 看暂存区改动；`git restore 文件` 丢弃未提交改动（不可恢复，慎用）；`git restore --staged 文件` 把文件移出暂存区。合并冲突时文件里出现 <<<<<<< 标记，手动选保留哪边再 add+commit。

## 动手练习

1. 跑 `python-lab/20-cli-git/main.py`，对照速查表在终端里逐条敲一遍 pwd、cd、ls；
2. 在任意练习仓库里改一个文件，走完 status → diff → add → commit 全流程；
3. 给练习仓库写一个 .gitignore 挡住 .env，再建个 .env 文件确认 status 里看不到它。

## 常见坑

- `git add .` 无脑全加，把 .env、临时文件一起提交；
- commit 前不看 status/diff，提交了不该提交的改动；
- 本地有未提交改动就 pull，冲突或被拒绝——先提交或暂存再 pull；
- `git restore` 丢弃的未提交改动找不回来，敲之前想清楚；
- .gitignore 写晚了：文件已被跟踪时加规则不生效，密钥进了历史要换密钥。

## 项目对照

你本地在 openidea 里点 Pull 同步晨曦推送的提交，写代码跑测试；推送、Issue、PR、删分支由晨曦做。懂三区和 status，是为了看懂 IDE 的 Git 面板和报错，不被状态搞懵。

## 小结

命令行是操作电脑的打字界面，路径、管道、重定向是基本功。Git 三区模型 + 日常流（pull → 改 → status/diff → add → commit → push）覆盖九成场景，.gitignore 提前写好挡住环境、缓存和密钥。

## 本章自检

1. 改了文件没 add，status 里是什么状态？commit 会带上它吗？
2. pull 时本地有未提交改动会怎样？
3. restore 撤销的改动能找回吗？
4. 日常流的顺序是什么？为什么开始前先 pull？
5. 文件已被跟踪后加进 .gitignore 为什么没用？怎么办？

<details><summary>答案</summary>

1. 未暂存修改；commit 只提交暂存区，不带它。
2. 可能冲突或被拒绝，先提交或暂存再 pull。
3. 不能，未提交改动丢弃不可恢复。
4. pull → 改 → status/diff → add → commit → push；先 pull 避免基于旧代码改、减少冲突。
5. .gitignore 只对未跟踪文件生效；先 git rm --cached 取消跟踪，密钥进过历史还要换密钥。

</details>
