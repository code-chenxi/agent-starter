# 运行：python weekly-lab/week02/main.py
"""阶段 2 / 第 2 周：真实模型 API 与结构化输出。

对应周记：docs/weekly/WEEK2.md
要点：模型输出先过结构校验再使用，缺字段直接报错而不是 500。
纯标准库模拟结构化输出解析，不发真实请求。
"""

import json
from dataclasses import dataclass


@dataclass
class ToolCall:
    tool: str
    arguments: dict


def parse_tool_call(raw: str) -> ToolCall:
    """把模型返回的 JSON 文本校验成 ToolCall。"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("模型输出不是合法 JSON") from exc
    if not isinstance(data, dict):
        raise ValueError("模型输出必须是对象")
    tool = data.get("tool")
    arguments = data.get("arguments")
    if not isinstance(tool, str) or not tool.strip():
        raise ValueError("缺少 tool 字段")
    if not isinstance(arguments, dict):
        raise ValueError("arguments 必须是对象")
    return ToolCall(tool=tool.strip(), arguments=arguments)


def main() -> None:
    call = parse_tool_call('{"tool": "calc", "arguments": {"a": 1}}')
    assert call.tool == "calc" and call.arguments == {"a": 1}
    for bad in ("not json", "[]", '{"arguments": {}}',
                '{"tool": "calc", "arguments": []}'):
        try:
            parse_tool_call(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad!r} 应被拒绝")
    print("断言通过：第 2 周结构化输出校验")


if __name__ == "__main__":
    main()
