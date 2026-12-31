# 运行：python companion-lab/06-llm-api/main.py
"""配套知识 06-llm-api：mock 模拟 Chat Completions 与 Tool Calling。

不真连任何模型服务；mock 响应形状按 OpenAI 兼容接口的公开形态构造。
"""

import json

from pydantic import BaseModel


class WeatherArgs(BaseModel):
    city: str


def mock_chat_completion(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """模拟模型：有工具且用户问天气时返回 tool_calls，否则直接回答。"""
    last_user = [m for m in messages if m["role"] == "user"][-1]["content"]
    tool_result = [m for m in messages if m["role"] == "tool"]
    if tool_result:
        return {
            "choices": [{"message": {"role": "assistant",
                                      "content": f"根据工具结果：{tool_result[-1]['content']}"}}],
            "usage": {"prompt_tokens": 80, "completion_tokens": 30},
        }
    if tools and "天气" in last_user:
        return {
            "choices": [{"message": {"role": "assistant", "content": None,
                                      "tool_calls": [{
                                          "id": "call_1", "type": "function",
                                          "function": {"name": "get_weather",
                                                       "arguments": json.dumps({"city": "上海"})},
                                      }]}}],
            "usage": {"prompt_tokens": 60, "completion_tokens": 20},
        }
    return {
        "choices": [{"message": {"role": "assistant", "content": "（mock 回复）你好"}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10},
    }


def get_weather(city: str) -> str:
    return f"{city}晴，25°C（mock 数据）"


def main() -> None:
    tools = [{
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的当前天气",
            "parameters": {"type": "object",
                           "properties": {"city": {"type": "string"}},
                           "required": ["city"]},
        },
    }]
    messages = [
        {"role": "system", "content": "你是一个简洁的助手"},
        {"role": "user", "content": "上海天气怎么样？"},
    ]

    resp = mock_chat_completion(messages, tools)
    call = resp["choices"][0]["message"]["tool_calls"][0]
    print("模型请求调用工具:", call["function"]["name"], call["function"]["arguments"])

    # 代码侧校验参数后执行工具（模型只给意图，执行在本地）
    args = WeatherArgs.model_validate_json(call["function"]["arguments"])
    result = get_weather(args.city)
    print("本地执行结果:", result)

    messages.append({"role": "assistant", "content": None, "tool_calls": [call]})
    messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    final = mock_chat_completion(messages, tools)
    print("最终回复:", final["choices"][0]["message"]["content"])
    print("usage:", final["usage"])

    assert args.city == "上海"
    assert "上海晴" in final["choices"][0]["message"]["content"]
    print("断言通过：Tool Calling 全流程 mock 跑通，未真连模型")


if __name__ == "__main__":
    main()
