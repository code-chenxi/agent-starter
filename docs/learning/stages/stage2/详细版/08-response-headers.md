# 响应头（清单 阶段2 08-response-headers）

> 官方：https://fastapi.tiangolo.com/advanced/response-headers/
> 提炼版：`docs/learning/stages/stage2/提炼版/08-response-headers.md`，示例：`examples/stage2/08_response_headers.py`

## 这节解决什么问题

响应头是给机器看的元信息：缓存策略、限流余量、请求 id、下载文件名，都通过 response.headers 或装饰器 headers 声明。

对照 agent-starter：每个响应带 X-Request-Id 方便查日志；/chat 限流时回 X-RateLimit-Remaining；导出记录时用 Content-Disposition 指定文件名。

## 核心要点展开

- **两种写法**：运行时 response.headers['X-...']=... 赋值；文档声明走 responses={200: {'headers': {...}}}。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **X- 前缀是惯例**：自定义头常用 X- 开头，如 X-Request-Id、X-RateLimit-Remaining。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **缓存头决定 CDN 行为**：Cache-Control 写错，接口数据会被缓存到怀疑人生。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **Content-Disposition 管下载**：attachment; filename=... 让浏览器弹下载而非打开。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **头名大小写不敏感**：HTTP/2 全小写，读的时候别按大小写较真。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 运行时动态头

注入 Response 参数改 headers，适合随请求变化的值，如请求 id、剩余配额。

```python
@app.get('/chat')
def chat(response: Response):
    response.headers['X-Request-Id'] = uuid4().hex
    return {...}
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 在 responses 里声明头

responses 的 headers 字段把响应头写进 OpenAPI 文档，适合固定语义的头；运行时仍要自己赋值，声明不会自动产生值。

```python
@app.get('/x', responses={200: {'headers': {'X-Custom': {'description': 'demo'}}}})
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 下载与缓存

文件下载配 Content-Disposition；接口数据默认 no-store 或短缓存，静态资源才长缓存，别一刀切。

```python
response.headers['Content-Disposition'] = 'attachment; filename=report.csv'
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **把敏感信息放响应头**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **Cache-Control 乱设导致数据不刷新**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **头值含中文没编码，下载文件名乱码**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **以为装饰器声明了头就会自动有值——运行时还得自己填**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：每个响应带 X-Request-Id 方便查日志；/chat 限流时回 X-RateLimit-Remaining；导出记录时用 Content-Disposition 指定文件名。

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

- [ ] 能给响应加请求 id 与限流头
- [ ] 知道下载头怎么写
- [ ] 区分声明与赋值
- [ ] 示例 `examples/stage2/08_response_headers.py` 能独立跑通并看懂每条断言
