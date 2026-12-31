# 运行：python weekly-lab/week04/main.py
"""阶段 2 / 第 4 周：流式响应与错误处理。

对应周记：docs/weekly/WEEK4.md
要点：流式输出逐块产出；中途出错也要发一个明确的 error 事件，
而不是把连接悄悄断掉。
"""

import json


def stream_events(chunks, fail_at: int | None = None):
    """逐块产出 SSE 风格事件；fail_at 处模拟上游出错。"""
    for index, chunk in enumerate(chunks):
        if fail_at is not None and index == fail_at:
            yield {"type": "error", "detail": "上游模型出错"}
            return
        yield {"type": "delta", "text": chunk}
    yield {"type": "done"}


def to_sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


def main() -> None:
    ok = list(stream_events(["你", "好"]))
    assert [e["type"] for e in ok] == ["delta", "delta", "done"]
    bad = list(stream_events(["你", "好", "吗"], fail_at=1))
    assert bad[-1]["type"] == "error" and len(bad) == 2
    assert to_sse({"type": "done"}).startswith("data: {")
    print("断言通过：第 4 周流式事件与错误事件")


if __name__ == "__main__":
    main()
