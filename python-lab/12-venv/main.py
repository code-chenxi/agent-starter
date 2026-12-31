# 运行：python python-lab/12-venv/main.py
"""阶段 0 · 12 虚拟环境和包：官方教程第 12 章示例（venv 创建、当前解释器信息、requirements 格式）。

不联网、不实际 pip 安装；在临时目录创建一个不带 pip 的虚拟环境验证结构后自动清理。
"""

import sys
import tempfile
import venv
from pathlib import Path


def parse_requirements(text):
    """解析 pip freeze 格式（名称==版本），对应 12.3 的 requirements.txt。"""
    packages = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        name, sep, version = line.partition("==")
        assert sep, f"requirements 行格式应为 名称==版本：{line}"
        packages[name] = version
    return packages


def main():
    """逐项验证官方示例并打印结果。"""
    # 12.1/12.2 当前解释器与是否已在虚拟环境中
    in_venv = sys.prefix != sys.base_prefix
    print("python:", sys.version.split()[0], "| executable:", sys.executable)
    print("sys.prefix:", sys.prefix, "| 已在虚拟环境中:", in_venv)

    # 12.2 用 venv 模块在临时目录创建虚拟环境（等价于 python -m venv tutorial-env）
    with tempfile.TemporaryDirectory() as tmp:
        env_dir = Path(tmp) / "tutorial-env"
        venv.EnvBuilder(with_pip=False).create(env_dir)
        assert (env_dir / "pyvenv.cfg").exists()
        # Windows 为 Scripts，Unix/macOS 为 bin；激活脚本在对应目录下
        scripts_dir = env_dir / ("Scripts" if sys.platform == "win32" else "bin")
        assert scripts_dir.is_dir()
        cfg = (env_dir / "pyvenv.cfg").read_text(encoding="utf-8")
        assert "home" in cfg
        print("已创建虚拟环境:", env_dir.name, "| 激活脚本目录:", scripts_dir.name)
        print("激活命令示例: source tutorial-env/bin/activate（Windows: tutorial-env\\Scripts\\activate）")

    # 12.3 使用 pip 管理包：解析 freeze 输出的 requirements.txt
    requirements = "novas==3.1.1.3\nnumpy==1.9.2\nrequests==2.7.0\n"
    packages = parse_requirements(requirements)
    assert packages == {"novas": "3.1.1.3", "numpy": "1.9.2", "requests": "2.7.0"}
    # 指定版本安装的写法与 freeze 格式一致
    assert parse_requirements("requests==2.6.0") == {"requests": "2.6.0"}
    print("requirements.txt 解析:", packages)
    print("pip 常用命令: python -m pip install 包名 / --upgrade / uninstall / show / list / freeze")
    print("全部断言通过")


if __name__ == "__main__":
    main()
