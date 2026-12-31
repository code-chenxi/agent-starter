# 运行：python weekly-lab/week09/main.py
"""阶段 2 / 第 9 周：可选 LangGraph 编排。

对应周记：docs/weekly/WEEK9.md
要点：把 Agent 流程拆成节点与条件边，状态在节点间传递；
不用框架也能看清图编排的本质。
"""


def run_graph(nodes: dict, edges: dict, state: dict,
              start: str = "plan", max_steps: int = 10) -> dict:
    """edges[node] 是函数：看状态决定下一个节点名，None 表示结束。"""
    current = start
    for _ in range(max_steps):
        state = nodes[current](state)
        nxt = edges[current](state)
        if nxt is None:
            return state
        current = nxt
    raise RuntimeError("图执行超过最大步数")


def main() -> None:
    nodes = {
        "plan": lambda s: {**s, "plan": "先查资料"},
        "act": lambda s: {**s, "done": s.get("retries", 0) >= 1,
                          "retries": s.get("retries", 0) + 1},
        "finish": lambda s: {**s, "answer": "完成"},
    }
    edges = {
        "plan": lambda s: "act",
        "act": lambda s: "finish" if s["done"] else "act",
        "finish": lambda s: None,
    }
    final = run_graph(nodes, edges, {})
    assert final["answer"] == "完成" and final["retries"] == 2
    print("断言通过：第 9 周节点图编排与条件边")


if __name__ == "__main__":
    main()
