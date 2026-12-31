# 运行：python python-lab/20-cli-git/main.py
# 阶段0 Python 学习 · 20：命令行与 Git 基础（清单 0.15）——速查打印
cheatsheet = [
    "pwd / cd / ls(dir)        看目录、切目录、列文件",
    "git status               看三区状态，先敲这个",
    "git add .                改动进暂存区",
    "git commit -m '说明'      暂存区存档",
    "git pull / git push      拉取 / 推送",
    "git switch -c 分支名      建并切换分支",
    "git log --oneline        看历史",
    "git diff                 看未暂存改动",
]
for line in cheatsheet:
    print(line)
print("20 跑完")
