# 阶段 0-20 01-学习版：命令行与 Git 基础（清单 0.15）

02-复习版见 `../提炼版/20-cli-git.md`。配套代码：`examples/stage0/20_cli_git.py`（打印速查）。讲解均为自写。

## 命令行基础

终端是打字操作电脑的界面。最常用：`pwd` 看当前目录（Windows cmd 用 `cd` 不带参数），`ls`/`dir` 列文件，`cd 路径` 切目录，`cd ..` 回上一级，`mkdir` 建目录。路径分绝对（`D:\Dev\agent-starter` 从盘符开始）和相对（`docs/learning` 从当前目录算），带空格的路径用引号包。

管道 `|` 把前一个命令输出喂给后一个，如 `git log --oneline | head`；重定向 `>` 把输出写进文件覆盖，`>>` 追加。环境变量是系统级键值配置，`echo $PATH`（Windows `echo %PATH%`）看命令搜索路径；项目密钥放 .env 文件不进 Git，程序启动时读入。

## Git 三区模型

```text
工作区（改文件） --git add--> 暂存区（挑选） --git commit--> 仓库（存档）
```

`git status` 随时看三区状态，这是最该先敲的命令。`git add 文件` 把改动放进暂存区，`git add .` 全放；`git commit -m "说明"` 把暂存区存成一个版本。提交说明写清做了什么，项目规范是英文多行带事件编号。

## 同步与分支

`git pull` 把远程新提交拉到本地合并，`git push` 把本地提交推到远程。分支是平行版本线：`git switch -c feature` 建并切到新分支，`git switch main` 切回，`git branch` 列分支。项目流程是每任务开分支、提 PR 合并、删分支，远程只留 main。

## 查看与撤销

`git log --oneline` 看提交历史一行一条；`git diff` 看未暂存改动，`git diff --staged` 看暂存区改动；`git restore 文件` 丢弃未提交改动（不可恢复，慎用）；`git restore --staged 文件` 把文件移出暂存区。合并冲突时文件里出现 <<<<<<< 标记，手动选保留哪边再 add+commit。

## 项目对照

你本地在 openidea 里点 Pull 同步晨曦推送的提交，写代码跑测试；推送、Issue、PR、删分支由晨曦做。懂三区和 status，是为了看懂 IDE 的 Git 面板和报错，不被状态搞懵。

## 本章自检

1. 改了文件没 add，status 里是什么状态？commit 会带上它吗？
2. pull 时本地有未提交改动会怎样？
3. restore 撤销的改动能找回吗？

<details><summary>答案</summary>

1. 未暂存修改；commit 只提交暂存区，不带它。
2. 可能冲突或被拒绝，先提交或暂存再 pull。
3. 不能，未提交改动丢弃不可恢复。

</details>
