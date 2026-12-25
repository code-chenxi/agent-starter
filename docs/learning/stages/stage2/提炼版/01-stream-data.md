# 流式数据 ⭐

清单：[阶段2 01-stream-data](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/stream-data/（MIT 许可）

## 本节目标

- 能写出 NDJSON 与 SSE 两种流并说清区别
- 能解释为什么流中途出错不能改状态码
- 知道防代理缓冲的两个响应头
- 断连清理写在 finally 里

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **StreamingResponse 接迭代器**：同步生成器、异步生成器、文件对象都能喂；每 yield 一块就发一块
- **media_type 决定客户端怎么读**：纯文本 text/plain、NDJSON 用 application/x-ndjson、SSE 用 text/event-stream
- **流式绕过 response_model**：返回的是 Response 本体，框架不再校验/过滤字段，格式正确性归你
- **状态码与响应头先行**：响应头在第一块发出前就定死，中途出错改不了状态码，只能在流里发错误事件
- **异步生成器配 await**：调 LLM 的 async 客户端时用 async def + async for，别在流里阻塞事件循环
- **断连要收尾**：客户端断开后生成器会被关闭，finally 里释放上游连接/计费句柄
- **别攒批再发**：yield 前把全部内容 join 完等于没流式，首字延迟和非流式一样

</details>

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

## 项目对照（agent-starter）

对照 agent-starter 第2周：/chat 接 DeepSeek 流式时，上游每来一个 chunk 就 yield 一行 JSON（或 SSE 事件），前端逐字渲染；usage 统计放在流结束的最后一块，别等攒完再一次性返回。

## 一问一答（自测题）

**问**：StreamingResponse 喂什么？

<details><summary>看答案</summary>
同步/异步迭代器或文件对象，逐块发送。
</details>

**问**：浏览器前端选 SSE 还是 NDJSON？

<details><summary>看答案</summary>
SSE，EventSource 原生支持、自动重连。
</details>

**问**：上线后流变成一坨才到，先查什么？

<details><summary>看答案</summary>
代理缓冲，加 X-Accel-Buffering: no 并关 proxy_buffering。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

StreamingResponse 把一个迭代器/异步生成器逐块发给客户端，首字节不必等全部内容生成完——这正是 LLM 逐 token 输出的地基。

- yield 前 join 全部内容，假流式
- 中途出错想改状态码——响应头早已发出，只能发错误事件
