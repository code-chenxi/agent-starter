# 流式 JSON Lines：逐条推送结构化数据（清单 阶段1 43-stream-json-lines） ⭐

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/stream-json-lines/ 。配套示例：`examples/stage1/43_stream_json_lines.py`，详细版见 `../详细版/43-stream-json-lines.md`。

## 一句话理解

模型生成回复是逐 token 出的，等全部生成完再返回，用户要干等。流式响应让服务端**边产生边发送**，客户端边收边显示。
JSON Lines 格式：一行一个完整 JSON 对象，Content-Type 为 `application/jsonl`。FastAPI 0.134 起原生支持，路由里用 `yield` 代替 `return`。

## 核心要点

- **yield 即流式**：路由函数里用 `yield` 逐个产出条目，FastAPI 自动组装成流式响应；函数因此成为生成器（async 版是异步生成器）。
- **返回注解写 AsyncIterable[模型]**：`async def stream() -> AsyncIterable[Chunk]`，FastAPI 按模型校验、过滤、序列化每个条目，并写进 OpenAPI 文档。
- **一行一个 JSON**：响应体每行一个独立 JSON 对象，行与行用换行分隔。客户端按行切分、逐行 `json.loads`，不用等完整响应。
- **同步版用 Iterable**：普通 `def` 路由 yield 时注解写 `Iterable[Chunk]`，FastAPI 放线程池跑，不阻塞事件循环。
- **不写注解也能流**：省略返回注解时走 `jsonable_encoder` 转换，但失去校验与文档，性能也差些——新代码把注解写上。
- **状态码在首块前定死**：流一旦开始发送，HTTP 状态码和响应头已发出，中途出错不能改成 500，只能在流里发错误条目或直接断开。
- **适合机器消费**：JSON Lines 是给程序读的（httpx、fetch 流式读取）；浏览器原生 EventSource 读的是下一节的 SSE 格式。

## 最小例子

```python
from collections.abc import AsyncIterable
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Chunk(BaseModel):
    seq: int
    text: str

@app.post("/agent/stream")
async def stream_reply() -> AsyncIterable[Chunk]:
    for i, piece in enumerate(["计算", "结果", "是 101"]):
        yield Chunk(seq=i, text=piece)   # 产出一个就发一个
```

## 和 agent-starter 的关系

agent-starter 接流式模型接口后，`/agent/stream` 逐块 yield 文本片段，前端打字机式显示，首字延迟从「整段生成完」降到「第一个 token」。
工具调用事件也能混在流里：`{"type": "tool_call", ...}` 与 `{"type": "text", ...}` 用 type 字段区分，前端分别渲染。

## 自测题

1. JSON Lines 和普通 JSON 数组响应区别？
2. 流中途模型报错能改状态码吗？
3. 返回注解 AsyncIterable[Chunk] 的作用？

<details><summary>答案</summary>

1. 每行一个独立 JSON 对象、无外层括号逗号，可逐行解析、边收边处理。
2. 不能，响应头已发出，只能发错误条目或断开连接。
3. 让 FastAPI 逐条校验、过滤、序列化并生成文档。

</details>
