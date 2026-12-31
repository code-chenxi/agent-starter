# 运行：python python-lab/20-cli-git/main.py
# 阶段0 Python 学习 · 20：命令行与 Git 基础（清单 0.15）——速查打印
cheatsheet = [
    "pwd / cd / ls(dir)        看目录、切目录、列文件",
    "git status               看三区状态，先敲这个",
    "git diff                 看未暂存改动",
    "git diff --staged        看暂存区改动",
    "git add <文件>            改动进暂存区（按文件挑）",
    "git commit -m '说明'      暂存区存档",
    "git pull / git push      拉取 / 推送",
    "git switch -c 分支名      建并切换分支",
    "git log --oneline        看历史",
    "git restore <文件>        丢弃未提交改动（不可恢复）",
    "git restore --staged <文件>  移出暂存区",
]
for line in cheatsheet:
    print(line)

print("--- 日常流 ---")
daily_flow = [
    "1. git pull            先拉远程最新",
    "2. 改代码、跑测试",
    "3. git status / diff   确认改了什么",
    "4. git add <文件>       挑选进暂存区",
    "5. git commit -m '说明' 存成一个版本",
    "6. git push            推到远程才算同步",
]
for line in daily_flow:
    print(line)

print("--- .gitignore 示例（挡住环境/缓存/密钥）---")
gitignore = [".venv/", "__pycache__/", "*.pyc", ".env", ".DS_Store"]
for line in gitignore:
    print(line)

# 三区状态模拟：文件改动在三区之间移动
state = {"工作区": ["app.py 已修改"], "暂存区": [], "仓库": []}
print("改文件后:", state)
state["暂存区"].append(state["工作区"].pop())   # git add app.py
print("add 后:  ", state)
state["仓库"].append(state["暂存区"].pop())     # git commit
print("commit 后:", state)
print("20 跑完")
