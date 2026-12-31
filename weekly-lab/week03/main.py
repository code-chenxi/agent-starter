# 运行：python weekly-lab/week03/main.py
"""阶段 2 / 第 3 周：从零构建 Agent Loop。

对应周记：docs/weekly/WEEK3.md
要点：模型决定调工具 -> 执行工具 -> 结果回填 -> 直到给出最终回答；
循环必须有步数上限，防止无限转。
"""


def run_agent(decide, tools: dict, max_steps: int = 5) -> str:
    """decide(history) 返回 ("tool", 名称, 参数) 或 ("final", 文本)。"""
    history: list = []
    for _ in range(max_steps):
        action = decide(history)
        if action[0] == "final":
            return action[1]
        _, name, arguments = action
        if name not in tools:
            raise ValueError(f"未知工具：{name}")
        result = tools[name](**arguments)
        history.append((name, arguments, result))
    raise RuntimeError("超过最大步数，停止循环")


def main() -> None:
    tools = {"add": lambda a, b: a + b}

    def decide(history):
        if not history:
            return ("tool", "add", {"a": 2, "b": 3})
        return ("final", f"结果是 {history[-1][2]}")

    assert run_agent(decide, tools) == "结果是 5"
    try:
        run_agent(lambda h: ("tool", "add", {"a": 1, "b": 1}), tools, 3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("无限调工具应被步数上限拦住")
    print("断言通过：第 3 周 Agent Loop")


if __name__ == "__main__":
    main()
