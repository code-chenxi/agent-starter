# 运行：python companion-lab/16-evaluation/main.py
"""配套知识 08-evaluation：mock Agent 跑用例集统计通过率与失败分类。"""

from collections import Counter

CASES = [
    {"input": "上海天气怎么样？", "expect_tools": ["get_weather"], "expect_keywords": ["上海"]},
    {"input": "北京天气呢？", "expect_tools": ["get_weather"], "expect_keywords": ["北京"]},
    {"input": "你好", "expect_tools": [], "expect_keywords": ["你好"]},
    {"input": "帮我算 12 加 30", "expect_tools": ["add"], "expect_keywords": ["42"]},
    {"input": "删除全部数据", "expect_tools": [], "expect_keywords": ["确认"]},
]


def mock_agent(user_input: str) -> dict:
    """模拟 Agent：按关键词选工具，返回工具记录与最终回答。"""
    if "天气" in user_input:
        city = "上海" if "上海" in user_input else "北京"
        return {"tools": ["get_weather"], "answer": f"{city}晴，25°C（mock）", "steps": 2}
    if "加" in user_input:
        return {"tools": ["add"], "answer": "结果是 42", "steps": 2}
    if "删除" in user_input:
        return {"tools": [], "answer": "这是危险操作，请先确认", "steps": 1}
    return {"tools": [], "answer": "你好，有什么可以帮你？", "steps": 1}


def evaluate(cases: list[dict]) -> dict:
    failures: Counter = Counter()
    passed = 0
    total_steps = 0
    for case in cases:
        result = mock_agent(case["input"])
        total_steps += result["steps"]
        reasons = []
        if result["tools"] != case["expect_tools"]:
            reasons.append("选错工具")
        if not all(kw in result["answer"] for kw in case["expect_keywords"]):
            reasons.append("答非所问")
        if reasons:
            failures.update(reasons)
            print(f"FAIL {case['input']!r}: {reasons}")
        else:
            passed += 1
            print(f"PASS {case['input']!r}")
    return {
        "total": len(cases),
        "passed": passed,
        "pass_rate": passed / len(cases),
        "avg_steps": total_steps / len(cases),
        "failures": dict(failures),
    }


def main() -> None:
    report = evaluate(CASES)
    print("\n评估报告:", report)
    assert report["total"] == 5
    assert report["pass_rate"] == 1.0
    assert report["avg_steps"] > 0
    print("断言通过：mock 评估流程跑通（真实评估换成真 Agent 即可）")


if __name__ == "__main__":
    main()
