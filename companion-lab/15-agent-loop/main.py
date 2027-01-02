# 运行：python companion-lab/15-agent-loop/main.py
"""配套知识 07-agent-loop：mock 模型驱动完整 Agent Loop，不真连模型。"""

import json


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, tuple] = {}

    def register(self, name: str, func, description: str) -> None:
        self._tools[name] = (func, description)

    def schemas(self) -> list[dict]:
        return [
            {"type": "function", "function": {"name": n, "description": d}}
            for n, (_, d) in self._tools.items()
        ]

    def execute(self, name: str, arguments: str) -> str:
        if name not in self._tools:
            return f"错误：未知工具 {name}"
        func, _ = self._tools[name]
        try:
            return str(func(**json.loads(arguments)))
        except Exception as e:  # 错误回喂给模型，而不是崩溃
            return f"错误：{type(e).__name__}: {e}"


def mock_llm(messages: list[dict]) -> dict:
    """模拟模型决策：先查天气，拿到结果后给最终回答。"""
    tool_msgs = [m for m in messages if m["role"] == "tool"]
    if not tool_msgs:
        return {"role": "assistant", "content": None, "tool_calls": [{
            "id": "c1", "function": {"name": "get_weather",
                                     "arguments": json.dumps({"city": "上海"})}}]}
    return {"role": "assistant", "content": f"结论：{tool_msgs[-1]['content']}"}


def run_agent(user_input: str, registry: ToolRegistry, max_steps: int = 5) -> str:
    messages = [{"role": "user", "content": user_input}]
    for step in range(1, max_steps + 1):
        message = mock_llm(messages)
        if not message.get("tool_calls"):
            print(f"第{step}步：模型给出最终回答")
            return message["content"]
        messages.append(message)
        for call in message["tool_calls"]:
            name = call["function"]["name"]
            result = registry.execute(name, call["function"]["arguments"])
            print(f"第{step}步：调用工具 {name} -> {result}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return "已达到最大步数，未能完成任务"


def main() -> None:
    registry = ToolRegistry()
    registry.register("get_weather", lambda city: f"{city}晴，25°C（mock）", "查询城市天气")
    registry.register("add", lambda a, b: a + b, "两数相加")
    print("已注册工具:", [s["function"]["name"] for s in registry.schemas()])

    answer = run_agent("上海天气怎么样？", registry)
    print("最终回答:", answer)
    assert "上海晴" in answer

    # 错误回喂演示：未知工具不崩溃，返回错误文本
    err = registry.execute("not_exist", "{}")
    print("未知工具执行结果:", err)
    assert err.startswith("错误")

    print("断言通过：Agent Loop 与工具注册表 mock 跑通")


if __name__ == "__main__":
    main()
