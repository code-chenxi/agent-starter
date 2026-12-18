# 中间件进阶（清单 阶段2 16-middleware）

> 官方：https://fastapi.tiangolo.com/advanced/middleware/
> 提炼版：`docs/learning/stages/stage2/提炼版/16-middleware.md`，示例：`examples/stage2/16_middleware.py`

## 这节解决什么问题

中间件包住整个应用：请求进来先过它、响应出去再过它。计时、请求 id、压缩、跨域都住在这一层。

对照 agent-starter：加一个计时中间件回 X-Process-Time；上线开 GZip 压缩 JSON；CORS 已在阶段1 40节。流式 /chat 要验证中间件不把流攒批。

## 核心要点展开

- **洋葱模型**：后加的中间件先执行（最外层），顺序写反行为就变。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **BaseHTTPMiddleware 易写**：call_next(request) 前后加逻辑；但流式响应要小心缓冲。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **纯 ASGI 中间件更底层**：直接操作 scope/receive/send，性能好但难写。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **现成中间件优先**：CORS、GZip、TrustedHost 都是官方/Starlette 现成的。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **中间件里别做业务**：鉴权细粒度归依赖，中间件管全站横切。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **异常也要穿过中间件**：计时/日志类中间件用 try/finally 保证记录。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 计时中间件

call_next 前记时、后算耗时塞响应头。注意 BaseHTTPMiddleware 对 StreamingResponse 可能缓冲，流式接口要实测。

```python
@app.middleware('http')
async def timer(request, call_next):
    start = time.perf_counter()
    resp = await call_next(request)
    resp.headers['X-Process-Time'] = str(time.perf_counter()-start)
    return resp
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 执行顺序

add_middleware 的顺序与执行顺序相反：最后加的最先跑。CORS 通常要放外层，保证预检请求先被处理。

```python
app.add_middleware(GZipMiddleware)   # 内层
app.add_middleware(CORSMiddleware)   # 外层先跑
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 现成三件套

CORSMiddleware 跨域、GZipMiddleware 压缩大 JSON、TrustedHostMiddleware 限制 Host 头防投毒。先用现成，再自造。

```python
from fastapi.middleware.gzip import GZipMiddleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **中间件顺序写反，CORS 预检被拦**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **BaseHTTPMiddleware 缓冲流式响应，逐字输出变一坨**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **中间件里抛异常没被处理，响应头丢失**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **在中间件做细粒度鉴权，与依赖重复**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：加一个计时中间件回 X-Process-Time；上线开 GZip 压缩 JSON；CORS 已在阶段1 40节。流式 /chat 要验证中间件不把流攒批。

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

- [ ] 能写计时中间件
- [ ] 说清洋葱顺序
- [ ] 知道流式+中间件要实测
- [ ] 示例 `examples/stage2/16_middleware.py` 能独立跑通并看懂每条断言
