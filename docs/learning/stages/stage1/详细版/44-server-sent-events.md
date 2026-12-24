# 服务器推送事件 SSE：浏览器原生流式 ⭐

清单：[阶段1 44-server-sent-events](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/server-sent-events/

SSE（Server-Sent Events）是浏览器原生支持的服务端推送格式：`text/event-stream`，前端用 `EventSource` 订阅，断线自动重连。
FastAPI 0.135 起原生支持：路由 yield 条目并声明 `response_class=EventSourceResponse`，其余和 JSON Lines 几乎一样。

## 本节目标

- 能说清 SSE 线缆格式（data/event/id/retry）
- 会用 EventSourceResponse + yield 写 SSE
- 知道 Last-Event-ID 重连续传与心跳

## 核心要点速览

- **格式是字段块**：每个事件由 `data:`、`event:`、`id:`、`retry:` 等行组成，事件间空行分隔。data 里通常放 JSON 字符串。
- **两件套导入**：`from fastapi.sse import EventSourceResponse, ServerSentEvent`；路由加 `response_class=EventSourceResponse` 后 yield 即可。
- **yield 普通模型也行**：yield Pydantic 模型会自动 JSON 编码进 `data:` 字段；要带事件名/id 时 yield `ServerSentEvent(data=..., event=..., id=...)`。
- **raw_data 发原始文本**：`ServerSentEvent(raw_data="[DONE]")` 不做 JSON 编码，适合日志行和结束哨兵值；与 `data` 二选一，不能同时给。
- **断线重连带 Last-Event-ID**：浏览器重连时自动带上最后收到的事件 id 在 `Last-Event-ID` 头里，服务端据此续传，前提是每个事件都给了 id。
- **POST 也能 SSE**：SSE 不限于 GET。聊天类接口用 POST 带请求体、响应流式推 token，是常见组合（浏览器 EventSource 只支持 GET，POST 要用 fetch 手读流）。
- **EventSource 的限制**：原生 EventSource 不能自定义请求头（带不了 Authorization），认证要靠 Cookie；需要带 JWT 头时用 fetch 流式读取自己解析。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

**问**：SSE 心跳用什么形式？

<details><summary>看答案</summary>
注释行（冒号开头），如 ServerSentEvent(comment=...)。
</details>

## 2. 线缆格式长什么样

```text
event: token
id: 0
data: "计算"

event: token
id: 1
data: "结果"

event: done
data: [DONE]

```

每个事件是若干 `字段: 值` 行，空行表示事件结束。`data` 可多行（拼起来），`event` 是事件名（前端 `addEventListener("token", ...)` 按名订阅），`id` 给重连续传用，`retry` 告诉浏览器重连间隔毫秒数，冒号开头的行是注释（常用作心跳保活）。

**问**：重连续传靠什么头？

<details><summary>看答案</summary>
Last-Event-ID，浏览器重连时自动带上。
</details>

## 3. FastAPI 写法：两种 yield

```python
# 简单版：yield 模型，自动进 data 字段
@app.get("/items/stream", response_class=EventSourceResponse)
async def sse_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

# 完整版：yield ServerSentEvent 控制 event/id/retry
yield ServerSentEvent(data=item, event="item_update", id=str(i), retry=5000)
yield ServerSentEvent(comment="心跳")          # 注释行保活
yield ServerSentEvent(raw_data="[DONE]", event="done")
```

返回注解同样重要：`AsyncIterable[Item]` 让 FastAPI 校验序列化；`AsyncIterable[ServerSentEvent]` 则声明事件形状。同步 `def` 路由用 `Iterable[...]`，规则与 43 节一致。

**问**：POST SSE 适合什么场景？

<details><summary>看答案</summary>
聊天类：请求体传 prompt，响应流式推 token。
</details>

## 4. 重连续传：Last-Event-ID

```python
@app.get("/items/stream", response_class=EventSourceResponse)
async def stream_items(last_event_id: Annotated[int | None, Header()] = None):
    start = last_event_id + 1 if last_event_id is not None else 0
    ...
```

浏览器断线重连时自动在头里带最后收到的 id。服务端能续传的前提是事件可重放（数据还在、序号稳定）。Agent 生成流一般不可重放（模型不会重演同一段），重连只能重新生成或提示失败——给事件编 id 前先想清续传语义，别给前端假希望。

## 5. 心跳与代理超时

长连接闲置时，代理和负载均衡会按空闲超时掐断。定期发注释行心跳（如每 15 秒 `ServerSentEvent(comment="ping")`）保持连接活跃，前端忽略注释即可。模型思考久、首 token 慢的场景尤其需要，否则用户看到的是连接被重置的报错。

## 6. SSE 与 JSON Lines 怎么选

两者能力接近，差别在生态：SSE 有浏览器原生 EventSource（自动重连、按事件名订阅），但 GET only、不能带自定义头；JSON Lines 格式更简单、POST 天然、带头自由，但解析和重连要自己写。agent-starter 若前端用 fetch + JWT，走 JSON Lines 或 fetch 读 SSE 都顺；若做通知类推送且 Cookie 认证，SSE 原生最省事。选定一种贯穿项目，别两个接口两种流格式。

## 7. 示例验证点

配套示例验证：POST 聊天流的响应 Content-Type 为 `text/event-stream`，文本含 `event: token` 与结束哨兵 `[DONE]`；带 `Last-Event-ID` 请求续传接口，只收到之后的事件。解析时按空行切事件、按行拆字段，和浏览器做的事一致。

## 8. 常见坑

- 用原生 EventSource 又想带 JWT 头——带不了，提前选 Cookie 或 fetch 手读。
- 长连接不发心跳，被代理空闲超时掐断还以为是代码 bug。
- 给不可重放的生成流编 id 承诺续传，重连后内容对不上。
- `data` 与 `raw_data` 同时传，框架直接报错。
- 忘了 `response_class=EventSourceResponse`，yield 被当普通 JSON Lines 发出。

## 9. 落到 agent-starter

agent-starter 流式二选一建议：主聊天接口用 POST + fetch 手读（能带 JWT、能传长 prompt），格式在 JSON Lines 与 SSE 间选一并写进接口文档；
若后续做「任务完成通知」这类服务端主动推送，再单独上 SSE + EventSource。无论哪种，事件模型（type 区分 text/tool_call/done/error）保持一致，前端渲染层可复用。

## 总结

一句话：**SSE 是浏览器原生流式，EventSourceResponse + yield 即可**。id 支持断线续传，长连接记得心跳防代理超时。

## 本章自检

- [ ] 能说清 SSE 线缆格式（data/event/id/retry）
- [ ] 会用 EventSourceResponse + yield 写 SSE
- [ ] 知道 Last-Event-ID 重连续传与心跳
