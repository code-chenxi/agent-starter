# 服务器推送事件 SSE：浏览器原生流式 ⭐

清单：[阶段1 44-server-sent-events](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/server-sent-events/

## 本节目标

- 能说清 SSE 线缆格式（data/event/id/retry）
- 会用 EventSourceResponse + yield 写 SSE
- 知道 Last-Event-ID 重连续传与心跳

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **格式是字段块**：每个事件由 `data:`、`event:`、`id:`、`retry:` 等行组成，事件间空行分隔。data 里通常放 JSON 字符串。
- **两件套导入**：`from fastapi.sse import EventSourceResponse, ServerSentEvent`；路由加 `response_class=EventSourceResponse` 后 yield 即可。
- **yield 普通模型也行**：yield Pydantic 模型会自动 JSON 编码进 `data:` 字段；要带事件名/id 时 yield `ServerSentEvent(data=..., event=..., id=...)`。
- **raw_data 发原始文本**：`ServerSentEvent(raw_data="[DONE]")` 不做 JSON 编码，适合日志行和结束哨兵值；与 `data` 二选一，不能同时给。
- **断线重连带 Last-Event-ID**：浏览器重连时自动带上最后收到的事件 id 在 `Last-Event-ID` 头里，服务端据此续传，前提是每个事件都给了 id。
- **POST 也能 SSE**：SSE 不限于 GET。聊天类接口用 POST 带请求体、响应流式推 token，是常见组合（浏览器 EventSource 只支持 GET，POST 要用 fetch 手读流）。
- **EventSource 的限制**：原生 EventSource 不能自定义请求头（带不了 Authorization），认证要靠 Cookie；需要带 JWT 头时用 fetch 流式读取自己解析。

</details>

## 最小示例

```python
from collections.abc import AsyncIterable
from fastapi import FastAPI
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel

app = FastAPI()

class Prompt(BaseModel):
    text: str

@app.post("/chat/stream", response_class=EventSourceResponse)
async def stream_chat(prompt: Prompt) -> AsyncIterable[ServerSentEvent]:
    for i, word in enumerate(prompt.text.split()):
        yield ServerSentEvent(data=word, event="token", id=str(i))
    yield ServerSentEvent(raw_data="[DONE]", event="done")
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/items/stream&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">response_class=EventSourceResponse</span>)<br>
async def stream_items(<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">last_event_id</span>: Annotated[int | None, Header()] = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;start = <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">last_event_id</span> + 1 if last_event_id else 0<br>
&nbsp;&nbsp;&nbsp;&nbsp;for i in range(start, 10):<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;yield <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">ServerSentEvent(data={&quot;i&quot;: i}, id=str(i))</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">EventSourceResponse</b>：官方：声明 SSE 响应，Content-Type 自动 text/event-stream</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">ServerSentEvent</b>：控制 event/id/retry 字段，简单场景 yield 模型也行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Last-Event-ID</b>：浏览器断线重连自动带上次 id，服务端从断点续推</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. SSE 事件由哪些字段组成？
   <details><summary>看答案</summary>
   data/event/id/retry/comment 等行，空行分隔事件。
   </details>
2. data 与 raw_data 区别？
   <details><summary>看答案</summary>
   data 做 JSON 编码，raw_data 原样发送，二选一。
   </details>
3. EventSource 带不了 Authorization 头怎么办？
   <details><summary>看答案</summary>
   改 Cookie 认证，或用 fetch 流式读取手动解析。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**SSE 是浏览器原生流式，EventSourceResponse + yield 即可**。id 支持断线续传，长连接记得心跳防代理超时。
