# 运行：python weekly-lab/week06/main.py
"""阶段 2 / 第 6 周：工具扩展、审批与评估。

对应周记：docs/weekly/WEEK6.md
要点：危险工具先审批后执行；评估集跑通过率，改动前后可对比。
"""

DANGEROUS = {"delete_file", "send_email"}


def run_tool(name: str, approved: bool, tools: dict) -> str:
    if name in DANGEROUS and not approved:
        return "pending_approval"
    return tools[name]()


def evaluate(cases: list[tuple[str, str]], answer) -> float:
    """cases 为 (问题, 期望包含的关键词)，返回通过率。"""
    passed = sum(1 for q, keyword in cases if keyword in answer(q))
    return passed / len(cases) if cases else 0.0


def main() -> None:
    tools = {"delete_file": lambda: "deleted", "now": lambda: "12:00"}
    assert run_tool("delete_file", False, tools) == "pending_approval"
    assert run_tool("delete_file", True, tools) == "deleted"
    assert run_tool("now", False, tools) == "12:00"
    rate = evaluate(
        [("首都", "北京"), ("颜色", "蓝")],
        lambda q: {"首都": "北京是首都", "颜色": "红色"}[q],
    )
    assert rate == 0.5
    print("断言通过：第 6 周审批门与评估通过率")


if __name__ == "__main__":
    main()
