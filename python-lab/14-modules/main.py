# 运行：python python-lab/14-modules/main.py
# 阶段0 Python 学习 · 14：模块与包、导入机制（清单 0.9）
# 内容：sys.path / sys.modules 缓存 / __name__ / 临时小包演示相对导入与 __init__ 导出
import json
import sys
import tempfile
from pathlib import Path

print(json.dumps({"a": 1}))
print("本文件:", Path(__file__).name)
print("模块名 __name__ =", __name__)
assert __name__ == "__main__"  # 直接运行时是 __main__，被 import 时是模块名

# sys.path：模块查找顺序（脚本目录在最前，同名文件会遮蔽标准库）
print("sys.path 前三项:")
for p in sys.path[:3]:
    print("  ", p or "(空字符串=当前目录)")

# sys.modules 缓存：重复 import 拿到同一个对象，顶层只执行一次
import json as json_again

assert json is json_again
assert sys.modules["json"] is json
print("json 已缓存于 sys.modules，重复 import 不重跑")


# 在临时目录现造一个小包，演示相对导入与 __init__ 导出
def demo_package():
    with tempfile.TemporaryDirectory() as tmp:
        pkg = Path(tmp) / "demo_pkg"
        pkg.mkdir()
        (pkg / "tools.py").write_text(
            'def greet(name):\n    return f"你好，{name}"\n', encoding="utf-8"
        )
        # 包内模块用相对导入引用同包模块
        (pkg / "service.py").write_text(
            "from .tools import greet\n\n\n"
            'def welcome(name):\n    return greet(name) + "，欢迎来到演示包"\n',
            encoding="utf-8",
        )
        # __init__.py 统一导出，使用者不用记内部布局
        (pkg / "__init__.py").write_text(
            "from .service import welcome\n\n__all__ = ['welcome']\n", encoding="utf-8"
        )

        sys.path.insert(0, tmp)
        try:
            from demo_pkg import welcome  # 经 __init__ 导出
            from demo_pkg.service import welcome as welcome2

            assert welcome is welcome2
            result = welcome("小明")
            print("临时包相对导入结果:", result)
            assert result == "你好，小明，欢迎来到演示包"
            # 子模块的 __package__ 说明它属于哪个包（相对导入靠它）
            assert sys.modules["demo_pkg.service"].__package__ == "demo_pkg"
        finally:
            sys.path.remove(tmp)
            for name in [n for n in sys.modules if n.startswith("demo_pkg")]:
                del sys.modules[name]


def main():
    print("直接运行时才跑这里")
    demo_package()


if __name__ == "__main__":
    main()
print("14 跑完")
