# 运行：python agent-lab/01-model-api/main.py
"""阶段 3 Agent 开发 · 01：调用大模型 API 与结构化输出（纯标准库）。

不发真实请求：用假传输层模拟 OpenAI 兼容接口的响应形状，
演示「先校验结构、再使用」与错误分类。对应项目：
app/models/base.py 的 ModelClient/ModelResponse/ToolCall、
app/models/openai_compat.py 的 OpenAICompatibleClient、
app/models/mock.py 的 MockModelClient、app/models/factory.py
的 build_model_client()。真实校验用 Pydantic，这里用手写等价逻辑。
"""

import json
from dataclasses import dataclass


class ModelError(Exception):
    def __init__(self, code: str, retryable: bool):
        super().__init__(code)
        self.code = code
        self.retryable = retryable  # 暂时故障可重试，坏数据重试没用


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall]
    usage: dict


def parse_response(body: dict) -> ModelResponse:
    """把服务商 JSON 校验成内部契约；形状不对明确报错，不猜。"""
    try:
        choice = body["choices"][0]
        message = choice["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelError("MODEL_RESPONSE_INVALID", retryable=False) from exc
    if choice.get("finish_reason") == "length":
        raise ModelError("MODEL_OUTPUT_TRUNCATED", retryable=False)
    calls = []
    seen_ids = set()
    for raw in message.get("tool_calls") or []:
        function = raw.get("function") or {}
        # 线缆上 arguments 是 JSON 字符串，必须先解析再校验
        try:
            arguments = json.loads(function.get("arguments") or "")
        except json.JSONDecodeError as exc:
            raise ModelError("MODEL_RESPONSE_INVALID",
                             retryable=False) from exc
        call_id, name = raw.get("id"), function.get("name")
        if not call_id or not name or not isinstance(arguments, dict):
            raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
        if call_id in seen_ids:  # 重复 id 会让结果对不上号
            raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
        seen_ids.add(call_id)
        calls.append(ToolCall(call_id, name, arguments))
    content = message.get("content")
    if not content and not calls:  # 没内容又没工具调用 = 空响应
        raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
    usage = body.get("usage") or {}  # usage 缺失按 0，不崩
    return ModelResponse(content, calls, {
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
    })


def classify_http_error(status: int) -> ModelError:
    """先分清「重试有用」还是「改请求才有用」。"""
    if status in (408, 429) or status >= 500:
        return ModelError("MODEL_TRANSIENT", retryable=True)
    return ModelError("MODEL_PROVIDER_REJECTED", retryable=False)


def fake_transport(payload: dict) -> dict:
    """假传输层：测试注入它，离线、确定、不花额度。"""
    assert payload["messages"] and payload["tools"] is not None
    return {
        "choices": [{
            "finish_reason": "tool_calls",
            "message": {"content": None, "tool_calls": [{
                "id": "call-1",
                "function": {"name": "calculator",
                             "arguments": '{"expr": "12*8+5"}'},
            }]},
        }],
        "usage": {"prompt_tokens": 42, "completion_tokens": 9},
    }


def main() -> None:
    body = fake_transport({"messages": [{"role": "user", "content": "算一下"}],
                           "tools": []})
    response = parse_response(body)
    assert response.tool_calls[0].arguments == {"expr": "12*8+5"}
    assert response.usage["prompt_tokens"] == 42
    bad_bodies = [
        {},  # 缺 choices
        {"choices": [{"finish_reason": "length",
                      "message": {"content": "半截"}}]},  # 被截断
        {"choices": [{"finish_reason": "stop",
                      "message": {"content": None}}]},  # 空响应
        {"choices": [{"finish_reason": "tool_calls", "message": {
            "content": None, "tool_calls": [{
                "id": "c1", "function": {"name": "calculator",
                                         "arguments": "not json"}}]}}]},
    ]
    for bad in bad_bodies:
        try:
            parse_response(bad)
        except ModelError as error:
            assert not error.retryable
        else:
            raise AssertionError(f"坏响应应被拒绝：{bad}")
    assert classify_http_error(503).retryable
    assert classify_http_error(429).retryable
    assert not classify_http_error(401).retryable  # 鉴权失败重试没用
    print("断言通过：结构化输出校验、arguments 解析、错误分类、usage 缺失")
    print("对照项目：app/models/base.py 与 openai_compat.py 的 _parse_response")


if __name__ == "__main__":
    main()
