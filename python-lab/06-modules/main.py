# 运行：python python-lab/06-modules/main.py
"""阶段 0 Python 学习 · 06：6. 模块（官方教程第 6 章配套代码）。

配套文档：docs/learning/stages/stage0/06-modules.md
覆盖：import 的各种形式、__name__、模块搜索路径 sys.path、标准模块、
dir()、包与相对导入（在临时目录里现场建一个小包演示，不污染仓库）。
纯标准库，带断言自检。注：官方 3.15 的 lazy import 本地旧版本不支持，未演示。
"""

import builtins
import importlib
import sys
import tempfile
import types
from pathlib import Path

# ---- 导入模块：import / from ... import / as ----
import math
import math as m
from math import pi as math_pi
from math import sqrt

assert math.sqrt(16) == 4.0
assert m is math  # as 只是换个绑定名，仍是同一个模块
assert sqrt(9) == 3.0 and math_pi == math.pi
assert math.__name__ == "math"  # 模块内部通过 __name__ 获取模块名
print("导入形式：", math.__name__, sqrt(2))

# 官方示例的 fibo 模块：这里用 ModuleType 现场构造一个等价模块对象演示
fibo = types.ModuleType("fibo")


def _fib2(n):
    """返回小于 n 的斐波那契数列（对应官方 fibo.fib2）。"""
    result = []
    a, b = 0, 1
    while a < n:
        result.append(a)
        a, b = b, a + b
    return result


fibo.fib2 = _fib2
fibo.__name__ = "fibo"
assert fibo.fib2(100) == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
fib = fibo.fib2  # 经常使用某个函数，可以把它赋值给局部变量
assert fib(10) == [0, 1, 1, 2, 3, 5, 8]
print("fibo.fib2(100)：", fibo.fib2(100))

# ---- 6.1.1 以脚本方式执行模块：__name__ ----
# 直接运行本文件时 __name__ == "__main__"；被导入时则是模块名，
# 因此 if __name__ == "__main__": 里的代码只在作为脚本运行时执行。
assert __name__ == "__main__"
print("__name__：", __name__)

# ---- 6.1.2 模块搜索路径 ----
assert isinstance(sys.path, list) and len(sys.path) > 0
assert "sys" in sys.builtin_module_names  # 内置模块先被搜索
print("sys.path 首项（脚本所在目录）：", sys.path[0])

# ---- 6.2 标准模块 ----
assert sys.modules["math"] is math  # 已导入模块缓存在 sys.modules，每次会话只导入一次
print("标准模块 sys.version_info：", sys.version_info[:3])

# ---- 6.3 dir() 函数 ----
assert dir(fibo) == ["__name__", "fib2"] or "fib2" in dir(fibo)
assert "sqrt" in dir(math)
assert "abs" in dir(builtins) and "print" in dir(builtins)  # 内置名称定义在 builtins 中
local_names = dir()  # 无参数时列出当前已定义的名称
assert "math" in local_names and "fibo" in local_names
print("dir(fibo) 含 fib2：", "fib2" in dir(fibo))

# ---- 6.4 包：__init__.py、__all__、子模块导入、相对导入 ----
# 在临时目录建 sound 包（结构对应官方示例的简化版），加入 sys.path 后导入。
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    pkg = root / "sound"
    effects = pkg / "effects"
    effects.mkdir(parents=True)
    (pkg / "__init__.py").write_text('"""sound 包（演示用）。"""\n', encoding="utf-8")
    (effects / "__init__.py").write_text(
        '"""effects 子包。"""\n__all__ = ["echo"]\n', encoding="utf-8"
    )
    (effects / "echo.py").write_text(
        '"""echo 子模块。"""\n\n\ndef echofilter(text, delay=0.7):\n'
        '    """返回带回声标记的文本（演示用）。"""\n'
        '    return f"{text} (echo delay={delay})"\n',
        encoding="utf-8",
    )
    # surround 用相对导入引用同级 echo（对应 6.4.2）
    (effects / "surround.py").write_text(
        '"""surround 子模块，用相对导入引用同级 echo。"""\n'
        "from . import echo\n\n\n"
        "def surroundfilter(text):\n"
        '    """借 echo 实现环绕效果标记（演示用）。"""\n'
        '    return echo.echofilter(text, delay=1.0) + " +surround"\n',
        encoding="utf-8",
    )

    sys.path.insert(0, tmp)
    try:
        import sound.effects.echo  # 带点号模块名，必须通过全名引用

        assert sound.effects.echo.echofilter("hi") == "hi (echo delay=0.7)"

        from sound.effects import echo as echo_mod  # 不必加包前缀

        assert echo_mod is sound.effects.echo

        from sound.effects.echo import echofilter  # 直接导入函数

        assert echofilter("yo", delay=0.5) == "yo (echo delay=0.5)"

        import sound.effects as effects_pkg

        assert effects_pkg.__all__ == ["echo"]  # from package import * 的显式索引

        surround = importlib.import_module("sound.effects.surround")
        assert surround.surroundfilter("hey") == "hey (echo delay=1.0) +surround"
        print("包导入：", echofilter("hi"), "|", surround.surroundfilter("hey"))
    finally:
        sys.path.remove(tmp)
        for name in [n for n in sys.modules if n == "sound" or n.startswith("sound.")]:
            del sys.modules[name]

print("全部断言通过：06-modules")
