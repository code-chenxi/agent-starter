# 流式数据 ⭐（清单 阶段2 01-stream-data）

> 官方：https://fastapi.tiangolo.com/advanced/stream-data/

## 一句话

StreamingResponse 把一个迭代器/异步生成器逐块发给客户端，首字节不必等全部内容生成完——这正是 LLM 逐 token 输出的地基。

## 核心要点

- **StreamingResponse 接迭代器**：同步生成器、异步生成器、文件对象都能喂；每 yield 一块就发一块
- **media_type 决定客户端怎么读**：纯文本 text/plain、NDJSON 用 application/x-ndjson、SSE 用 text/event-stream
- **流式绕过 response_model**：返回的是 Response 本体，框架不再校验/过滤字段，格式正确性归你
- **状态码与响应头先行**：响应头在第一块发出前就定死，中途出错改不了状态码，只能在流里发错误事件
- **异步生成器配 await**：调 LLM 的 async 客户端时用 async def + async for，别在流里阻塞事件循环
- **断连要收尾**：客户端断开后生成器会被关闭，finally 里释放上游连接/计费句柄
- **别攒批再发**：yield 前把全部内容 join 完等于没流式，首字延迟和非流式一样

## 项目对照

对照 agent-starter 第2周：/chat 接 DeepSeek 流式时，上游每来一个 chunk 就 yield 一行 JSON（或 SSE 事件），前端逐字渲染；usage 统计放在流结束的最后一块，别等攒完再一次性返回。

## 最小示例

```python
from fastapi.responses import StreamingResponse

async def gen():
    for word in ['你', '好', '，', '世界']:
        yield word

@app.get('/stream')
def stream():
    return StreamingResponse(gen(), media_type='text/plain')
```

完整可运行示例：`examples/stage2/01_stream_data.py`

## 易错提醒

- yield 前 join 全部内容，假流式
- 中途出错想改状态码——响应头早已发出，只能发错误事件

## 自测题

1. StreamingResponse 喂什么？
   <details><summary>答案</summary>同步/异步迭代器或文件对象，逐块发送。</details>
2. 浏览器前端选 SSE 还是 NDJSON？
   <details><summary>答案</summary>SSE，EventSource 原生支持、自动重连。</details>
3. 上线后流变成一坨才到，先查什么？
   <details><summary>答案</summary>代理缓冲，加 X-Accel-Buffering: no 并关 proxy_buffering。</details>
