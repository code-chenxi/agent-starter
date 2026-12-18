# 流式数据 ⭐（清单 阶段2 01-stream-data）

> 官方：https://fastapi.tiangolo.com/advanced/stream-data/
> 提炼版：`docs/learning/stages/stage2/提炼版/01-stream-data.md`，示例：`examples/stage2/01_stream_data.py`

## 这节解决什么问题

StreamingResponse 把一个迭代器/异步生成器逐块发给客户端，首字节不必等全部内容生成完——这正是 LLM 逐 token 输出的地基。

对照 agent-starter 第2周：/chat 接 DeepSeek 流式时，上游每来一个 chunk 就 yield 一行 JSON（或 SSE 事件），前端逐字渲染；usage 统计放在流结束的最后一块，别等攒完再一次性返回。

## 核心要点展开

- **StreamingResponse 接迭代器**：同步生成器、异步生成器、文件对象都能喂；每 yield 一块就发一块。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **media_type 决定客户端怎么读**：纯文本 text/plain、NDJSON 用 application/x-ndjson、SSE 用 text/event-stream。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **流式绕过 response_model**：返回的是 Response 本体，框架不再校验/过滤字段，格式正确性归你。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **状态码与响应头先行**：响应头在第一块发出前就定死，中途出错改不了状态码，只能在流里发错误事件。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **异步生成器配 await**：调 LLM 的 async 客户端时用 async def + async for，别在流里阻塞事件循环。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **断连要收尾**：客户端断开后生成器会被关闭，finally 里释放上游连接/计费句柄。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **别攒批再发**：yield 前把全部内容 join 完等于没流式，首字延迟和非流式一样。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 最小流式：异步生成器

async 生成器每 yield 一次，Starlette 就把这块写进响应体。TestClient 会把整条流读完再返回，所以断言看到的是拼接结果；真实浏览器里是逐块到达。

```python
from fastapi.responses import StreamingResponse

async def gen():
    for word in ['你', '好', '，', '世界']:
        yield word

@app.get('/stream')
def stream():
    return StreamingResponse(gen(), media_type='text/plain')
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 三种常见格式怎么选

纯文本最简单但没结构；NDJSON 每行一个 JSON，适合程序消费、好解析；SSE 是 text/event-stream 加 data: 前缀，浏览器 EventSource 原生支持且能自动重连。Agent 前端在浏览器里优先 SSE，服务间调用优先 NDJSON。阶段1的 43/44 两节正是这两种格式的官方封装。

```python
# NDJSON: 每行一个 JSON 对象
async def ndjson():
    for i in range(3):
        yield json.dumps({'i': i}) + '\n'
# SSE: data: {...}\n\n  分隔事件
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 接 LLM 上游的形状

上游也是流：async for chunk in upstream 时逐块转发，不要先收集。转发时顺手累计 token 用量，流正常结束才落库；上游中途报错就 yield 一个 error 事件再关流，因为状态码已经是 200 发出去了。

```python
async def relay(upstream):
    try:
        async for chunk in upstream:
            yield chunk
    except Exception:
        yield 'data: {"error": "upstream"}\n\n'
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 4. 响应头与防缓冲

流式响应常加 Cache-Control: no-cache、X-Accel-Buffering: no，防止 Nginx 把小块攒批再发——本地直连好好的、上线变一坨，多半是代理缓冲。Content-Length 不要设，流长度事先未知，用 chunked 传输。

```python
StreamingResponse(gen(), headers={
    'Cache-Control': 'no-cache',
    'X-Accel-Buffering': 'no',
})
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 5. 断连、取消与清理

用户关页面后，服务器写下一块时会感知断连，生成器收到 GeneratorExit/CancelledError。把上游连接关闭、临时文件删除放进 finally；别在 except 里再 yield，流已经没人看了。长时间无数据时可周期性 yield 心跳注释行（如 SSE 的 : ping），防代理超时掐线。

```python
async def gen():
    try:
        yield 'data'
    finally:
        await upstream.close()  # 断连/正常结束都执行
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 6. 背压与慢客户端

客户端读得慢时，TCP 缓冲会反压到生成器，yield 自然变慢，这是好事。不要自己开无限队列把上游全读进内存再慢慢发，那会把流式变成内存炸弹。单块也别太小：逐 token 发没问题，逐字节发纯属浪费。

```python
# 反模式: chunks = [c async for c in upstream]  # 全攒完
# 正模式: async for c in upstream: yield c     # 逐块转发
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **yield 前 join 全部内容，假流式**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **中途出错想改状态码——响应头早已发出，只能发错误事件**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **忘了 X-Accel-Buffering: no，上线被 Nginx 攒批**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **在流里用同步阻塞调用（requests/time.sleep）卡住事件循环**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **断连不关上游连接，token 继续计费**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **给流式响应设 Content-Length 或 response_model，以为框架还会校验**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter 第2周：/chat 接 DeepSeek 流式时，上游每来一个 chunk 就 yield 一行 JSON（或 SSE 事件），前端逐字渲染；usage 统计放在流结束的最后一块，别等攒完再一次性返回。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能写出 NDJSON 与 SSE 两种流并说清区别
- [ ] 能解释为什么流中途出错不能改状态码
- [ ] 知道防代理缓冲的两个响应头
- [ ] 断连清理写在 finally 里
- [ ] 示例 `examples/stage2/01_stream_data.py` 能独立跑通并看懂每条断言
