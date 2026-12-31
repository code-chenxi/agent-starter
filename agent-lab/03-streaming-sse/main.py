# 运行：python agent-lab/03-streaming-sse/main.py
"""阶段 3 Agent 开发 · 03：流式响应 SSE（纯标准库）。

改编 weekly-lab/week04：类型化事件是唯一事实来源，SSE 只是
一种出口；帧格式 event 名 + 单行 JSON data；流中出错先发
error 帧再发 ok=false 的 done，已完成步骤不丢。对应项目：
app/api/sse.py 的 format_sse/parse_sse、app/api/streaming.py 的
stream_with_disconnect、app/agent/models.py 的 AgentEvent。
"""

import json


def format_sse(event_type: str, data: dict) -> str:
    """编解码只有一处：JSON 单行编码，多行文本不会破帧。"""
    return (f"event: {event_type}\n"
            f"data: {json.dumps(data, ensure_ascii=False)}\n\n")


def parse_sse(text: str) -> list[tuple[str, dict]]:
    frames = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        frames.append((lines["event"], json.loads(lines["data"])))
    return frames


def agent_events(request_id: str, fail: bool = False):
    """事件序列：status → tool_call → tool_result → token → done。"""
    yield "status", {"stage": "started", "request_id": request_id}
    yield "tool_call", {"tool": "calculator", "call_id": "call-1"}
    if fail:
        # 流已开始、状态码改不了：失败用 error 事件表达，
        # done 保留已完成信息且 ok=false，客户端据此分支
        yield "error", {"code": "MODEL_TIMEOUT", "message": "模型超时",
                        "request_id": request_id}
        yield "done", {"ok": False, "completed_steps": 0}
        return
    yield "tool_result", {"call_id": "call-1", "result": "101"}
    for chunk in ("结果", "是 101"):  # 完整回答切块 ≠ 模型逐 token 生成
        yield "token", {"text": chunk}
    yield "done", {"ok": True, "completed_steps": 1}


def collect(events) -> dict:
    """普通接口的消费方式：收齐同一条事件流拼装，不写第二套循环。"""
    text, ok = "", False
    for event_type, data in events:
        if event_type == "token":
            text += data["text"]
        if event_type == "done":
            ok = data["ok"]
    return {"ok": ok, "text": text}


def main() -> None:
    wire = "".join(format_sse(t, d) for t, d in agent_events("req-1"))
    frames = parse_sse(wire)
    assert [t for t, _ in frames] == [
        "status", "tool_call", "tool_result", "token", "token", "done"]
    assert frames[0][1]["request_id"] == "req-1"  # 一次请求一条链
    assert collect(agent_events("req-1")) == {"ok": True, "text": "结果是 101"}
    failed = list(agent_events("req-2", fail=True))
    assert [t for t, _ in failed] == ["status", "tool_call", "error", "done"]
    assert failed[-1][1]["ok"] is False
    assert set(failed[2][1]) == {"code", "message", "request_id"}
    print(wire, end="")
    print("断言通过：帧序、编解码往返、错误帧+done、两种出口同源")
    print("对照项目：POST /agent 与 POST /agent/stream 共用事件路径")


if __name__ == "__main__":
    main()
