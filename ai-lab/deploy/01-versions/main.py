# 运行：python ai-lab/deploy/01-versions/main.py
"""部署 01-versions 版本管理：读取已装包版本并判断约束。

只读本机环境，不安装、不升级任何包。
"""

from importlib.metadata import version


def parse(v: str) -> tuple[int, ...]:
    parts = []
    for piece in v.split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def satisfies(v: str, minimum: str, maximum_exclusive: str) -> bool:
    return parse(minimum) <= parse(v) < parse(maximum_exclusive)


def main() -> None:
    for pkg, lo, hi in [
        ("fastapi", "0.100", "1.0"),
        ("httpx", "0.27", "1.0"),
        ("pytest", "8.0", "10.0"),
    ]:
        v = version(pkg)
        ok = satisfies(v, lo, hi)
        print(f"{pkg}=={v}  约束 >={lo},<{hi}  满足: {ok}")
        assert ok, f"{pkg} 版本 {v} 不满足约束"

    # 语义化版本解析自检
    assert parse("0.168.3") == (0, 168, 3)
    assert satisfies("0.115.0", "0.100", "1.0")
    assert not satisfies("1.0.0", "0.100", "1.0")
    print("断言通过：版本解析与约束判断正确")


if __name__ == "__main__":
    main()
