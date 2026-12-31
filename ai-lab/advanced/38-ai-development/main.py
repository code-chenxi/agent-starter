# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/38-ai-development/main.py
"""阶段 2 / 38-ai-development：让 AI 智能体按官方技能写 FastAPI。

FastAPI 包里附带官方的智能体技能（agent skill），内容对着你项目里
实际安装的版本，装上后智能体写 FastAPI 代码时会自动参考它。
这一节以命令为主，代码只放一个最小应用当落点。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/38-ai-development/main.py`
"""

from fastapi import FastAPI

# 安装技能：在装好 FastAPI 的项目目录里运行 Library Skills，
#     uvx library-skills
# 然后选 FastAPI 技能；给 Codex 和大多数智能体选 .agents/skills，
# 给 Claude Code 选 .claude/skills，两个都选也行。
#
# 给智能体或脚本用的非交互版（不用一步步选）：
#     uvx library-skills install --skill fastapi --yes
# 顺带给 Claude Code 也装一份就再加 --claude：
#     uvx library-skills install --skill fastapi --yes --claude
#
# 再把应用入口点写进 pyproject.toml，FastAPI 的工具才找得到应用
# （本练习不动 ai-lab 的 pyproject.toml，这里只作示例）：
#
#     [tool.fastapi]
#     entrypoint = "main:app"
#
# main:app 指 main.py 里的 app 对象，模块名和变量名按自己项目改。
#
# 日常命令（细节见 36-fastapi-cli；在 ai-lab 里敲要带本节路径，
# 即顶部第一行注释的完整命令）：
#     uv run fastapi dev advanced/38-ai-development/main.py  # 本地开发，自动重载
#     uv run fastapi run advanced/38-ai-development/main.py  # 生产运行
#     uv run fastapi deploy   # 部署到官方托管平台 FastAPI Cloud
# 也可以手动部署到别的云或自己的服务器。
# 生成前端 SDK 看 31-generate-clients 那一节。
#
# 另外还有给 Codex 和 Claude Code 的 FastAPI Cloud 插件，
# 里面有建项目、用依赖自带技能的指导，以及部署、日志、环境变量相关内容；
# 就算不用 FastAPI Cloud，这些指导也用得上。

app = FastAPI()


@app.get("/")
def read_root():
    # 最小落点：技能装好后，让智能体在这个应用上加接口试试，
    # 看它是不是按当前版本的官方写法来写。
    return {"message": "Hello World"}
