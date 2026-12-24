# 流式 JSON Lines：逐条推送结构化数据 ⭐

清单：[阶段1 43-stream-json-lines](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/stream-json-lines/

## 本节目标

- 能说清 Agent 为什么必须流式输出
- 会用 yield + AsyncIterable 写 JSON Lines 流
- 知道中途出错与客户端断开怎么处理

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **yield 即流式**：路由函数里用 `yield` 逐个产出条目，FastAPI 自动组装成流式响应；函数因此成为生成器（async 版是异步生成器）。
- **返回注解写 AsyncIterable[模型]**：`async def stream() -> AsyncIterable[Chunk]`，FastAPI 按模型校验、过滤、序列化每个条目，并写进 OpenAPI 文档。
- **一行一个 JSON**：响应体每行一个独立 JSON 对象，行与行用换行分隔。客户端按行切分、逐行 `json.loads`，不用等完整响应。
- **同步版用 Iterable**：普通 `def` 路由 yield 时注解写 `Iterable[Chunk]`，FastAPI 放线程池跑，不阻塞事件循环。
- **不写注解也能流**：省略返回注解时走 `jsonable_encoder` 转换，但失去校验与文档，性能也差些——新代码把注解写上。
- **状态码在首块前定死**：流一旦开始发送，HTTP 状态码和响应头已发出，中途出错不能改成 500，只能在流里发错误条目或直接断开。
- **适合机器消费**：JSON Lines 是给程序读的（httpx、fetch 流式读取）；浏览器原生 EventSource 读的是下一节的 SSE 格式。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/agent/stream&quot;)<br>
async def stream_agent(req: AgentRequest) -&gt; <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">AsyncIterable[Chunk]</span>:<br>
&nbsp;&nbsp;&nbsp;&nbsp;async for chunk in run_agent(req):<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">yield Chunk(text=chunk)</span><br>
# 每行一个 JSON: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">{&quot;text&quot;: &quot;...&quot;}\n</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">AsyncIterable 注解</b>：官方：返回类型标异步可迭代，框架逐条序列化成一行 JSON</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">yield 逐条推</b>：生成一条推一条，客户端不用等全部完成</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">JSON Lines</b>：每行一个完整 JSON 对象，换行分隔，客户端逐行解析</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. JSON Lines 和普通 JSON 数组响应区别？
   <details><summary>看答案</summary>
   每行一个独立 JSON 对象、无外层括号逗号，可逐行解析、边收边处理。
   </details>
2. 流中途模型报错能改状态码吗？
   <details><summary>看答案</summary>
   不能，响应头已发出，只能发错误条目或断开连接。
   </details>
3. 返回注解 AsyncIterable[Chunk] 的作用？
   <details><summary>看答案</summary>
   让 FastAPI 逐条校验、过滤、序列化并生成文档。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**yield + AsyncIterable 就是 JSON Lines 流式**。逐条推送结构化数据，Agent 打字机效果靠它。
