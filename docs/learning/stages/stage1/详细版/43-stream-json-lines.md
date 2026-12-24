# 流式 JSON Lines：逐条推送结构化数据 ⭐

清单：[阶段1 43-stream-json-lines](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/stream-json-lines/

模型生成回复是逐 token 出的，等全部生成完再返回，用户要干等。流式响应让服务端**边产生边发送**，客户端边收边显示。
JSON Lines 格式：一行一个完整 JSON 对象，Content-Type 为 `application/jsonl`。FastAPI 0.134 起原生支持，路由里用 `yield` 代替 `return`。

## 本节目标

- 能说清 Agent 为什么必须流式输出
- 会用 yield + AsyncIterable 写 JSON Lines 流
- 知道中途出错与客户端断开怎么处理

## 核心要点速览

- **yield 即流式**：路由函数里用 `yield` 逐个产出条目，FastAPI 自动组装成流式响应；函数因此成为生成器（async 版是异步生成器）。
- **返回注解写 AsyncIterable[模型]**：`async def stream() -> AsyncIterable[Chunk]`，FastAPI 按模型校验、过滤、序列化每个条目，并写进 OpenAPI 文档。
- **一行一个 JSON**：响应体每行一个独立 JSON 对象，行与行用换行分隔。客户端按行切分、逐行 `json.loads`，不用等完整响应。
- **同步版用 Iterable**：普通 `def` 路由 yield 时注解写 `Iterable[Chunk]`，FastAPI 放线程池跑，不阻塞事件循环。
- **不写注解也能流**：省略返回注解时走 `jsonable_encoder` 转换，但失去校验与文档，性能也差些——新代码把注解写上。
- **状态码在首块前定死**：流一旦开始发送，HTTP 状态码和响应头已发出，中途出错不能改成 500，只能在流里发错误条目或直接断开。
- **适合机器消费**：JSON Lines 是给程序读的（httpx、fetch 流式读取）；浏览器原生 EventSource 读的是下一节的 SSE 格式。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

**问**：yield 路由为什么状态码改不了？

<details><summary>看答案</summary>
首块发出时响应头与状态码已经送出。
</details>

## 2. 为什么 Agent 必须流式

非流式调用的延迟等于整段生成时间，长回复要等十几秒，界面像卡死。流式把「首 token 延迟」和「总时长」解耦：第一个片段几百毫秒就到，用户看到它在动。除了文本，Agent 的中间过程（正在查工具、工具返回了什么）也适合逐条推——这正是 JSON Lines 的用武之地：每条事件结构化、可区分类型。

**问**：客户端断开时服务端要注意什么？

<details><summary>看答案</summary>
取消上游模型流，避免继续生成烧 token。
</details>

## 3. 写法：yield + AsyncIterable 注解

```python
@app.post("/agent/stream")
async def stream_reply(prompt: Prompt) -> AsyncIterable[Chunk]:
    async for piece in call_model_stream(prompt.text):
        yield Chunk(seq=..., text=piece)
```

注意三点：函数是 `async def` 且含 `yield`，它就是异步生成器函数，调用它不立即执行、逐个产出；注解 `AsyncIterable[Chunk]` 声明每条的形状；产出的对象会被 Pydantic 校验过滤，模型里没声明的字段不会漏出去（和 response_model 同理）。

**问**：流式变一次性返回先查什么？

<details><summary>看答案</summary>
中间件与反向代理的响应缓冲。
</details>

## 4. 客户端怎么读

```python
import httpx, json
with httpx.stream("POST", url, json={...}) as r:
    for line in r.iter_lines():
        if line:
            chunk = json.loads(line)
            print(chunk["text"], end="", flush=True)
```

按行迭代、逐行解析。前端 fetch 用 `response.body.getReader()` 读字节流，自己按换行切分并处理半行残留。空行要跳过（格式允许行间空行）。

## 5. 中途出错与断开

流开始后状态码已定死，所以错误处理要设计进协议：约定 `{"type": "error", "detail": "..."}` 条目，客户端收到就提示并停止；或直接断开让客户端走重连。客户端主动断开时，服务端生成器会收到取消，`async for` 上游模型流也要随之取消，否则白烧 token——在生成器里用 try/finally 关闭上游连接。

## 6. 与 SSE、WebSocket 怎么选

| 方式 | 方向 | 格式 | 典型场景 |
|---|---|---|---|
| JSON Lines | 服务端→客户端 | 一行一 JSON | 程序间流式、Agent 事件流 |
| SSE（44 节） | 服务端→客户端 | text/event-stream | 浏览器原生 EventSource、通知 |
| WebSocket（进阶） | 双向 | 自定义帧 | 实时聊天、协同、游戏 |

只需服务端推、客户端是自己写的前端代码，JSON Lines 和 SSE 都行；要用浏览器原生重连，选 SSE；需要客户端中途发消息（如打断生成），才上 WebSocket。

## 7. 中间件与代理的缓冲坑

流式最怕中间层缓冲：39 节的 `BaseHTTPMiddleware`、Nginx 默认 `proxy_buffering` 都会攒够一块再发，流式效果消失但功能看似正常。部署时关代理缓冲，本地联调若发现「还是一次性全出来」，先查这两处。响应头 `X-Accel-Buffering: no` 可对 Nginx 单独声明不缓冲。

## 8. 示例验证点

配套示例模拟模型逐块产出，验证：响应 Content-Type 是 `application/jsonl`；按行解析得到 3 个条目且顺序、内容正确；同步 `Iterable` 版接口同样可用。TestClient 会把流读完再返回，所以它验证的是格式与内容，逐块到达的时序要在真实 uvicorn + httpx 流式读取下感受。

## 9. 常见坑

- 在 async 路由里用同步阻塞调用逐块生成，卡住事件循环，其他请求一起等。
- 以为流中途还能返回 500，错误处理没设计进流协议。
- 客户端不处理半行/空行，JSON 解析随机失败。
- 中间件或 Nginx 缓冲响应，流式变一次性返回还不报错。

## 10. 落到 agent-starter

agent-starter 流式落地方案：新增 `POST /agent/stream`，事件模型统一为带 `type` 字段的联合类型——`text`（文本片段）、
`tool_call`（工具名与参数）、`tool_result`（执行结果）、`done`（含 token 用量）、`error`（失败原因）。mock 阶段先用假分片验证前端打字机效果，接真实模型时把上游流式接口的 chunk 转成本地事件模型，接口形状不变。落库（41 节）在流结束时一次性存完整回复，断开则存已产出部分并标记中断。

## 总结

一句话：**yield + AsyncIterable 就是 JSON Lines 流式**。逐条推送结构化数据，Agent 打字机效果靠它。

## 本章自检

- [ ] 能说清 Agent 为什么必须流式输出
- [ ] 会用 yield + AsyncIterable 写 JSON Lines 流
- [ ] 知道中途出错与客户端断开怎么处理
