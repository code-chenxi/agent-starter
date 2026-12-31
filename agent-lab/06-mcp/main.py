# 运行：python agent-lab/06-mcp/main.py
"""阶段 3 Agent 开发 · 06：MCP 与框架编排（纯标准库）。

改编 weekly-lab/week08 + week09：JSON-RPC 风格的工具发现/调用
（先 list 再 call、错误走协议返回），以及节点+条件边的图编排
最小形态。对应项目：app/mcp/server.py 的 create_server、
app/mcp/client.py 的 McpStdioClient、app/mcp/bridge.py 的
McpToolBridge / register_discovered_tools、app/mcp/schema.py 的
build_arguments_model；LangGraph 在 app/frameworks/
langgraph_adapter.py 的 LangGraphAgent / AgentGraphState。
"""

import json


class ToolServer:
    """模拟 MCP 服务端：工具带输入 schema 暴露，调用前本地校验。"""

    def __init__(self, tools: dict) -> None:
        # tools: 名称 -> (处理函数, 必填参数集合)
        self.tools = tools

    def handle(self, raw: str) -> str:
        request = json.loads(raw)
        method, req_id = request.get("method"), request.get("id")
        try:
            if method == "tools/list":
                result = {"tools": [
                    {"name": name, "inputSchema": {
                        "type": "object", "required": sorted(required)}}
                    for name, (_, required) in sorted(self.tools.items())]}
            elif method == "tools/call":
                params = request["params"]
                handler, required = self.tools[params["name"]]
                arguments = params.get("arguments", {})
                missing = required - arguments.keys()
                if missing:  # 参数不合法不浪费一次协议往返
                    raise ValueError(f"缺少参数：{sorted(missing)}")
                result = {"content": handler(**arguments)}
            else:
                raise ValueError(f"未知方法：{method}")
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "result": result}, ensure_ascii=False)
        except Exception as exc:  # 错误分型走协议返回，不崩进程
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "error": {"message": str(exc)}},
                              ensure_ascii=False)


def run_graph(nodes: dict, edges: dict, state: dict,
              start: str = "model", max_steps: int = 10) -> dict:
    """图编排本质：状态在节点间传递，条件边看状态决定去向。

    LangGraph 的 StateGraph 就是把这件事做成框架：节点返回
    局部状态更新、条件边只做路由不做业务、环必须有步数上限。
    """
    current = start
    for _ in range(max_steps):
        state = {**state, **nodes[current](state)}  # 局部更新合并
        nxt = edges[current](state)
        if nxt is None:
            return state
        current = nxt
    raise RuntimeError("图执行超过最大步数")


def main() -> None:
    server = ToolServer({"calculator": (lambda expr: "101", {"expr"})})
    listed = json.loads(server.handle(
        '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'))
    assert listed["result"]["tools"][0]["name"] == "calculator"
    assert listed["result"]["tools"][0]["inputSchema"]["required"] == ["expr"]
    called = json.loads(server.handle(
        '{"jsonrpc":"2.0","id":2,"method":"tools/call",'
        '"params":{"name":"calculator","arguments":{"expr":"12*8+5"}}}'))
    assert called["result"]["content"] == "101"
    for bad in ('{"jsonrpc":"2.0","id":3,"method":"nope"}',
                '{"jsonrpc":"2.0","id":4,"method":"tools/call",'
                '"params":{"name":"calculator","arguments":{}}}'):
        assert "error" in json.loads(server.handle(bad))

    # model → tools → model 的环，与手动 Agent Loop 同构
    nodes = {
        "model": lambda s: {"pending": [] if s.get("tool_done")
                            else ["calculator"],
                            "answer": "完成" if s.get("tool_done") else None},
        "tools": lambda s: {"tool_done": True, "pending": []},
    }
    edges = {
        "model": lambda s: "tools" if s["pending"] else None,
        "tools": lambda s: "model",
    }
    final = run_graph(nodes, edges, {})
    assert final["answer"] == "完成" and final["tool_done"]
    print("断言通过：工具发现/schema、协议调用、错误返回、图编排环")
    print("对照项目：python -m app.mcp --list 与 AGENT_ORCHESTRATOR=langgraph")


if __name__ == "__main__":
    main()
