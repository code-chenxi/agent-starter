# 错误处理（清单 阶段1 24-handling-errors）⭐

提炼版。详细版见 `../详细版/24-handling-errors.md`。
配套代码：`examples/stage1/24_handling_errors.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/handling-errors/

## 一句话

**业务错误抛 `HTTPException`，领域错误用自定义异常 + 处理器统一映射，校验失败框架自动 422**，错误格式全站保持一致。

## 要点

- `raise HTTPException(status_code=404, detail="未知工具: x")`，响应体是 `{"detail": ...}`，这是 FastAPI 的标准错误形状。
- `detail` 可以是 dict：带上 `code` 字段给前端分发，如 `{"code": "unknown_tool", "available": [...]}`，比解析文案可靠。
- `HTTPException` 可带 `headers`：401 必须带 `WWW-Authenticate: Bearer`，规范要求、客户端靠它判断认证方式。
- **自定义异常 + `@app.exception_handler`**：业务层抛 `QuotaExceeded`，处理器统一转 429，领域代码不感知 HTTP。
- 校验错误可覆盖：注册 `RequestValidationError` 处理器，把默认的 detail 列表改成自家统一信封（如带 `code: validation_error`）。
- 不要捕获所有异常再回 200：未预料的 bug 应是 500 并留日志，藏起来只会让问题更难查。
- 错误码分工：404 找不到、401 没认证、403 没权限、409 冲突、422 参数/语义不合法、429 限流、500 服务端 bug。
- 抛错信息给人看、错误码给程序看，两者都给；敏感内部细节（堆栈、SQL、密钥）绝不进 detail。
- 处理器注册在 app 上全局生效，注册顺序与异常类型匹配：更具体的异常类优先于父类。

## 最小代码

```python
@app.get("/tools/{name}")
def get_tool(name: str):
    if name not in TOOLS:
        raise HTTPException(status_code=404, detail=f"未知工具: {name}")
    return {"name": name}

class QuotaExceeded(Exception):
    def __init__(self, limit: int): self.limit = limit

@app.exception_handler(QuotaExceeded)
async def quota_handler(request: Request, exc: QuotaExceeded):
    return JSONResponse(status_code=429,
                        content={"detail": "配额用完", "code": "quota_exceeded"})
```

## 项目对照（agent-starter）

- 现在 `/agent` 已在抛 422（模型输出不合法、未知工具、工具执行失败），本节是把这套做法规范化：给每类错误加 `code`。
- 工具执行失败要分层：参数不对是 422，工具内部崩溃应记录日志并回 500 或专用业务码，不要一律压成 422。
- 将来接真实模型后，限流/配额用自定义异常映射 429，模型超时映射 504，前端按 code 提示重试。
- 类比 Spring：`@ControllerAdvice` + `@ExceptionHandler` 就是 exception_handler，`ResponseStatusException` 近似 HTTPException。

## 自测题

1. `detail` 用 dict 比纯字符串好在哪？
2. 自定义异常处理器解决什么问题？
3. 为什么未预料的 bug 不该捕获后回 200？

<details><summary>答案</summary>

1. 带 `code` 等结构化字段，前端按码分发，不必解析中文文案。
2. 业务层只抛领域异常，HTTP 状态码与格式在处理器一处统一映射，解耦且一致。
3. 监控看不到错误、日志定位困难，等于把 bug 藏起来；应回 500 并记录。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/handling-errors/
错误格式一旦对外发布就别乱改，调用方都按它写了分支。
