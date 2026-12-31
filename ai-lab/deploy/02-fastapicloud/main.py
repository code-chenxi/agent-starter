# 运行：python ai-lab/deploy/02-fastapicloud/main.py
"""部署 02-fastapicloud：本地模拟部署前校验，不真连任何平台。

校验内容：app 入口可导入、依赖声明存在、必需环境变量名齐全（只查名字）。
"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

REQUIRED_ENV_NAMES = ["LLM_API_KEY"]  # 只声明名字，示例不读取真值


def main() -> None:
    print("== 托管平台部署前本地校验（模拟，未真连平台）==")

    # 1. 入口可导入
    import app as app_module

    assert hasattr(app_module, "app"), "app.py 里应有 app 对象"
    print(f"1. 入口 OK: app.py 中的 app = {type(app_module.app).__name__}")

    # 2. 依赖声明存在
    pyproject = REPO / "pyproject.toml"
    assert pyproject.exists(), "缺少 pyproject.toml"
    print("2. 依赖声明 OK: pyproject.toml 存在")

    # 3. 环境变量只查名字是否已在本地设置（不打印真值）
    for name in REQUIRED_ENV_NAMES:
        present = name in os.environ
        print(f"3. 环境变量 {name}: 本地已设置={present}（部署时在平台控制台填写）")

    print("校验完成：结构满足托管部署前提，实际部署命令以官方页为准")


if __name__ == "__main__":
    main()
