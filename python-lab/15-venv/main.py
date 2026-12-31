# 运行：python python-lab/15-venv/main.py
# 阶段0 Python 学习 · 15：虚拟环境与包管理（清单 0.10）——检查当前环境
# 内容：sys.prefix/base_prefix 判断虚拟环境 / pyvenv.cfg / site-packages 位置
import sys
import sysconfig
from pathlib import Path

print("Python 版本:", sys.version.split()[0])
print("解释器路径:", sys.executable)
print("sys.prefix（当前环境）:", sys.prefix)
print("sys.base_prefix（基础 Python）:", sys.base_prefix)

in_venv = sys.prefix != sys.base_prefix
print("是否在虚拟环境:", in_venv)

# site-packages：第三方包实际装到的目录
site_packages = sysconfig.get_paths()["purelib"]
print("site-packages:", site_packages)
assert Path(site_packages).is_dir()

if in_venv:
    # 虚拟环境靠 pyvenv.cfg 记录基础 Python，激活只是改 PATH
    cfg = Path(sys.prefix) / "pyvenv.cfg"
    print("pyvenv.cfg 存在:", cfg.is_file())
    assert cfg.is_file()
    for line in cfg.read_text(encoding="utf-8").splitlines():
        if line.startswith(("home", "include-system-site-packages", "version")):
            print("  ", line.strip())
    # 包目录应在环境内部，与系统隔离
    assert site_packages.startswith(sys.prefix)
else:
    print("提示: 当前不在虚拟环境里，pip 装包会进系统 Python。")
    print("建环境: python -m venv .venv 或 uv venv；再用 .venv 的 python 运行本文件对比。")

print()
print("常用命令速记:")
print("  uv add fastapi        # 加运行时依赖，更新 pyproject.toml + uv.lock")
print("  uv add --dev pytest   # 加开发依赖组")
print("  uv sync               # 按锁文件复现环境（部署加 --no-dev）")
print("  uv run python main.py # 在环境里运行")
print("15 跑完")
