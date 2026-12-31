# 运行：python weekly-lab/week08/main.py
"""阶段 2 / 第 8 周：MCP。

对应周记：docs/weekly/WEEK8.md
要点：MCP 用 JSON-RPC 暴露工具清单与调用；客户端先 list_tools
再 call_tool，错误以 error 对象返回而不是抛崩进程。
"""

import json


class ToolServer:
    def __init__(self, tools: dict):
        self.tools = tools

    def handle(self, raw: str) -> str:
        request = json.loads(raw)
        method, req_id = request.get("method"), request.get("id")
        try:
            if method == "tools/list":
                result = {"tools": sorted(self.tools)}
            elif method == "tools/call":
                params = request["params"]
                result = {"content": self.tools[params["name"]](
                    **params.get("arguments", {}))}
            else:
                raise ValueError(f"未知方法：{method}")
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "result": result}, ensure_ascii=False)
        except Exception as exc:  # 错误也走协议返回
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "error": {"message": str(exc)}},
                              ensure_ascii=False)


def main() -> None:
    server = ToolServer({"add": lambda a, b: a + b})
    listed = json.loads(server.handle(
        '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'))
    assert listed["result"]["tools"] == ["add"]
    called = json.loads(server.handle(
        '{"jsonrpc":"2.0","id":2,"method":"tools/call",'
        '"params":{"name":"add","arguments":{"a":1,"b":2}}}'))
    assert called["result"]["content"] == 3
    bad = json.loads(server.handle(
        '{"jsonrpc":"2.0","id":3,"method":"nope"}'))
    assert "error" in bad
    print("断言通过：第 8 周 MCP 风格 JSON-RPC 工具桥")


if __name__ == "__main__":
    main()
