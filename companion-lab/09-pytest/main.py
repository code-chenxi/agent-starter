# 运行：python companion-lab/09-pytest/main.py
"""配套知识 01-pytest：自带小测试的示例。

两种运行方式：
  直接运行: .venv-learning/bin/python companion-lab/09-pytest/main.py
  pytest 收集: .venv-learning/bin/python -m pytest companion-lab/09-pytest/main.py -q
"""

import pytest


def count_words(text: str) -> int:
    return len([w for w in text.split() if w])


@pytest.fixture
def sample_text() -> str:
    return "agent starter 学习计划"


@pytest.mark.parametrize(
    "text,expected",
    [("", 0), ("你好", 1), ("a b c", 3), ("  多  空格  ", 2)],
)
def test_count_words(text: str, expected: int) -> None:
    assert count_words(text) == expected


def test_fixture_injection(sample_text: str) -> None:
    assert count_words(sample_text) == 3


def test_monkeypatch_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "test-only")
    import os

    assert os.environ["LLM_API_KEY"] == "test-only"


def main() -> None:
    # 直接运行时手动执行等价断言（fixture/monkeypatch 由 pytest 注入，此处模拟）
    assert count_words("") == 0
    assert count_words("a b c") == 3
    assert count_words("agent starter 学习计划") == 3
    print("直接运行断言通过；也可用 pytest 收集本文件跑全部用例")


if __name__ == "__main__":
    main()
