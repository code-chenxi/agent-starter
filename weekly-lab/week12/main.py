# 运行：python weekly-lab/week12/main.py
"""阶段 2 / 第 12 周：项目收尾与发布。

对应周记：docs/weekly/WEEK12.md
要点：发布前清单逐项核对，版本号语义化，更新日志写清
改动与验证结果，不编造数字。
"""


def next_version(version: str, kind: str) -> str:
    major, minor, patch = (int(part) for part in version.split("."))
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def release_ready(checks: dict[str, bool]) -> tuple[bool, list[str]]:
    missing = [name for name, ok in checks.items() if not ok]
    return (not missing, missing)


def main() -> None:
    assert next_version("0.15.1", "minor") == "0.16.0"
    assert next_version("0.15.1", "patch") == "0.15.2"
    ready, missing = release_ready(
        {"测试通过": True, "部署成功": True, "更新日志": False})
    assert not ready and missing == ["更新日志"]
    ready, _ = release_ready({"测试通过": True, "部署成功": True})
    assert ready
    print("断言通过：第 12 周版本与发布清单")


if __name__ == "__main__":
    main()
