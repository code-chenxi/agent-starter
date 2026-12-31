# 运行：python python-lab/15-venv/main.py
# 阶段0 Python 学习 · 15：虚拟环境与包管理（清单 0.10）——检查当前环境
import sys

print("Python 版本:", sys.version.split()[0])
print("解释器路径:", sys.executable)
in_venv = sys.prefix != sys.base_prefix
print("是否在虚拟环境:", in_venv)
print("15 跑完")
