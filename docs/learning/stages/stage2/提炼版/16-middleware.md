# 中间件进阶（清单 阶段2 16-middleware）

> 官方：https://fastapi.tiangolo.com/advanced/middleware/

## 一句话

中间件包住整个应用：请求进来先过它、响应出去再过它。计时、请求 id、压缩、跨域都住在这一层。

## 核心要点

- **洋葱模型**：后加的中间件先执行（最外层），顺序写反行为就变
- **BaseHTTPMiddleware 易写**：call_next(request) 前后加逻辑；但流式响应要小心缓冲
- **纯 ASGI 中间件更底层**：直接操作 scope/receive/send，性能好但难写
- **现成中间件优先**：CORS、GZip、TrustedHost 都是官方/Starlette 现成的
- **中间件里别做业务**：鉴权细粒度归依赖，中间件管全站横切
- **异常也要穿过中间件**：计时/日志类中间件用 try/finally 保证记录

## 项目对照

对照 agent-starter：加一个计时中间件回 X-Process-Time；上线开 GZip 压缩 JSON；CORS 已在阶段1 40节。流式 /chat 要验证中间件不把流攒批。

## 最小示例

```python
@app.middleware('http')
async def timer(request, call_next):
    start = time.perf_counter()
    resp = await call_next(request)
    resp.headers['X-Process-Time'] = str(time.perf_counter()-start)
    return resp
```

完整可运行示例：`examples/stage2/16_middleware.py`

## 易错提醒

- 中间件顺序写反，CORS 预检被拦
- BaseHTTPMiddleware 缓冲流式响应，逐字输出变一坨

## 自测题

1. 后加的中间件先跑还是后跑？
   <details><summary>答案</summary>先跑，它在最外层。</details>
2. 流式接口加中间件要注意什么？
   <details><summary>答案</summary>BaseHTTPMiddleware 可能缓冲，要实测。</details>
3. 压缩用哪个现成中间件？
   <details><summary>答案</summary>GZipMiddleware。</details>
