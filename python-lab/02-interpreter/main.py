# 运行：python python-lab/02-interpreter/main.py [任意参数...]
"""阶段 0 Python 学习 · 02：2. 使用 Python 的解释器。

对应文档：docs/learning/stages/stage0/02-interpreter.md
（Python 官方教程 3.15 中文版第 2 章）
演示：sys.argv 传入参数、解释器版本信息、交互模式的多行语句、
源码默认编码 UTF-8 与 codecs 编解码。
试一试：python python-lab/02-interpreter/main.py a b c
        python -c "import sys; print(sys.argv)" x y
"""

import codecs
import sys

# ---- 2.1.1 传入参数：脚本名与其他参数存到 sys.argv ----
print("sys.argv =", sys.argv)
assert isinstance(sys.argv, list) and len(sys.argv) >= 1
assert all(isinstance(arg, str) for arg in sys.argv)
# 以脚本方式运行时，sys.argv[0] 是脚本路径；其余是传入的参数
assert sys.argv[0].endswith("main.py")
print("脚本名 sys.argv[0] =", sys.argv[0])
print("其余参数 sys.argv[1:] =", sys.argv[1:])

# ---- 2.1.2 交互模式：进入解释器先显示版本信息 ----
print("Python 版本:", sys.version.split()[0])
assert sys.version_info.major == 3
print("解释器路径 sys.executable =", sys.executable)

# 交互模式里逐行输入的多行语句，在脚本里就是普通代码：
the_world_is_flat = True
if the_world_is_flat:
    print("Be careful not to fall off!")
assert the_world_is_flat is True

# ---- 2.2.1 源文件的字符编码：默认 UTF-8 ----
# 本文件没有写 coding 声明，中文字符串、注释都按 UTF-8 读取
greeting = "你好，Python"
assert greeting.encode("utf-8").decode("utf-8") == greeting
assert sys.getdefaultencoding() == "utf-8"
print(greeting, "| 默认编码:", sys.getdefaultencoding())

# encoding 可以是 Python 支持的任意一种 codecs
assert codecs.lookup("cp1252").name == "cp1252"
assert "café".encode("cp1252").decode("cp1252") == "café"
print("codecs.lookup('cp1252') =", codecs.lookup("cp1252").name)

print("02-interpreter 跑完")
