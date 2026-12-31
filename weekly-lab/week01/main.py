# 运行：python weekly-lab/week01/main.py
"""阶段 2 / 第 1 周：修复 starter，建立 pytest 基础。

对应周记：docs/weekly/WEEK1.md
要点：先写失败用例，再逐个修复；输入校验拒绝 bool、空白与非有限值。
"""

import math


def calc(a: float, b: float) -> float:
    """两个有限数相加；bool 与 inf/nan 直接拒绝。"""
    for value in (a, b):
        if isinstance(value, bool) or not math.isfinite(value):
            raise ValueError(f"不是有限数：{value!r}")
    result = a + b
    if not math.isfinite(result):
        raise ValueError("结果溢出为非有限数")
    return result


def clean_text(text: str) -> str:
    """去空白后为空即拒绝，返回规范化文本。"""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("文本不能为空")
    return cleaned


def main() -> None:
    assert calc(1, 2) == 3
    assert clean_text("  hi ") == "hi"
    for bad in (True, float("inf"), float("nan")):
        try:
            calc(bad, 1)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad!r} 应被拒绝")
    try:
        clean_text("   ")
    except ValueError:
        pass
    else:
        raise AssertionError("纯空白应被拒绝")
    print("断言通过：第 1 周输入校验")


if __name__ == "__main__":
    main()
