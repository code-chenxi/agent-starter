# 运行：python python-lab/14-interactive/main.py
"""阶段 0 Python 学习 · 14：交互式编辑和编辑历史（官方教程第 14 章）。

配套文档：docs/learning/stages/stage0/14-interactive.md
在脚本里演示交互式解释器背后的补全机制：rlcompleter 按 Tab 时查找
语句名称、当前局部变量、模块名，并对带点号表达式按属性补全；
编辑历史默认保存在用户目录的 .python_history。
"""

import keyword
import rlcompleter
from pathlib import Path

# 模拟交互会话命名空间：局部变量 + 已导入模块
import string

namespace = {"string": string, "my_value": 42, "my_list": [1, 2, 3]}
completer = rlcompleter.Completer(namespace)


def completions(text: str) -> list[str]:
    """收集 completer 对 text 的全部补全建议（state 从 0 递增直到 None）。"""
    results, state = [], 0
    while (candidate := completer.complete(text, state)) is not None:
        results.append(candidate)
        state += 1
    return results


# 补全当前局部变量
mine = completions("my_")
print("my_ 的补全:", mine)
assert "my_value" in mine and "my_list" in mine

# 带点号表达式：对点号前部分求值，再按属性补全（string.a -> ascii_letters 等）
attrs = completions("string.a")
print("string.a 的补全:", attrs)
assert "string.ascii_letters" in attrs

# 补全 Python 语句名称（关键字）
assert "for" in keyword.kwlist
print("关键字示例:", keyword.kwlist[:5], "...")

# 编辑历史默认文件：用户目录下的 .python_history（只打印路径，不读写）
history_file = Path.home() / ".python_history"
assert history_file.name == ".python_history"
print("编辑历史文件:", history_file)

# 增强型替代品（本章 14.2）：IPython、bpython
alternatives = {"IPython": "https://ipython.org/", "bpython": "https://bpython-interpreter.org/"}
assert all(url.startswith("https://") for url in alternatives.values())
print("增强型交互式解释器:", alternatives)
print("断言全部通过")
