# 阶段 0-14：模块与包、导入机制（清单 0.9）
import json
from pathlib import Path

print(json.dumps({"a": 1}))
print(Path(__file__).name)
print("模块名 __name__ =", __name__)


def main():
    print("直接运行时才跑这里")


if __name__ == "__main__":
    main()
print("14 跑完")
