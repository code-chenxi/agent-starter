# 运行：python python-lab/16-appendix/main.py
"""阶段 0 Python 学习 · 16：附录（官方教程第 16 章）。

配套文档：docs/learning/stages/stage0/16-appendix.md
演示附录要点：交互模式提示符与环境变量、可执行脚本 shebang、
PYTHONSTARTUP 启动文件在脚本中的显式执行、site 定制模块位置，
以及 KeyboardInterrupt 可被 try 语句处理。
"""

import os
import site
import sys
import tempfile
from pathlib import Path

# 16.1 交互模式：提示符 sys.ps1/sys.ps2 只在交互模式下存在，脚本里可自设
assert sys.stdin is not None
ps1, ps2 = getattr(sys, "ps1", ">>> "), getattr(sys, "ps2", "... ")
assert ps1.strip() == ">>>" and ps2.strip() == "..."
print(f"主提示符 {ps1!r}，辅助提示符 {ps2!r}；新 shell 可用 PYTHON_BASIC_REPL 禁用")

# 16.1.1 错误处理：执行中键入中断引发 KeyboardInterrupt，可由 try 处理
try:
    raise KeyboardInterrupt
except KeyboardInterrupt:
    print("KeyboardInterrupt 已被 try/except 处理")

# 16.1.2 可执行脚本：shebang 必须是文件前两个字符，Unix 行尾
shebang = "#!/usr/bin/env python3\n"
assert shebang[:2] == "#!" and shebang.endswith("\n") and "\r" not in shebang
print("shebang:", shebang.strip(), "（类 Unix 再 chmod +x；Windows 关联 .py/.pyw）")

# 16.1.3 交互式启动文件：脚本中需显式执行 PYTHONSTARTUP 指向的文件
with tempfile.TemporaryDirectory() as tmp:
    startup = Path(tmp) / "startup.py"
    startup.write_text("startup_value = 42\n", encoding="utf-8")
    os.environ["PYTHONSTARTUP"] = str(startup)
    namespace: dict = {}
    filename = os.environ.get("PYTHONSTARTUP")
    if filename and os.path.isfile(filename):
        with open(filename, encoding="utf-8") as fobj:
            startup_file = fobj.read()
        exec(startup_file, namespace)
    assert namespace["startup_value"] == 42
    print("PYTHONSTARTUP 启动文件已显式执行，startup_value =", namespace["startup_value"])

# 16.1.4 定制模块：usercustomize.py 放在用户 site-packages，-s 可禁用自动导入
user_site = site.getusersitepackages()
assert isinstance(user_site, str) and user_site
print("用户 site-packages:", user_site)
print("在此放 usercustomize.py 影响每次启动；sitecustomize 由管理员放全局目录且先导入")
print("断言全部通过")
