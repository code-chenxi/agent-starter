# 错误处理⭐

清单：[阶段1 24-handling-errors](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/handling-errors/

## 本节目标

- 会用 `HTTPException` 抛带结构化 detail 与 headers 的错误。
- 会用自定义异常 + 处理器把领域错误统一映射成 HTTP 响应。
- 能覆盖校验错误格式，并为 agent-starter 设计错误码分工。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- `raise HTTPException(status_code=404, detail="未知工具: x")`，响应体是 `{"detail": ...}`，这是 FastAPI 的标准错误形状。
- `detail` 可以是 dict：带上 `code` 字段给前端分发，如 `{"code": "unknown_tool", "available": [...]}`，比解析文案可靠。
- `HTTPException` 可带 `headers`：401 必须带 `WWW-Authenticate: Bearer`，规范要求、客户端靠它判断认证方式。
- **自定义异常 + `@app.exception_handler`**：业务层抛 `QuotaExceeded`，处理器统一转 429，领域代码不感知 HTTP。
- 校验错误可覆盖：注册 `RequestValidationError` 处理器，把默认的 detail 列表改成自家统一信封（如带 `code: validation_error`）。
- 不要捕获所有异常再回 200：未预料的 bug 应是 500 并留日志，藏起来只会让问题更难查。
- 错误码分工：404 找不到、401 没认证、403 没权限、409 冲突、422 参数/语义不合法、429 限流、500 服务端 bug。
- 抛错信息给人看、错误码给程序看，两者都给；敏感内部细节（堆栈、SQL、密钥）绝不进 detail。
- 处理器注册在 app 上全局生效，注册顺序与异常类型匹配：更具体的异常类优先于父类。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/items/{item_id}&quot;)<br>
def read_item(item_id: str):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if item_id not in items:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">raise HTTPException</span>(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">status_code=404</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">detail=&quot;Item not found&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;item&quot;: items[item_id]}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">raise HTTPException</b>：官方标准抛法：raise 不是 return，框架接住转成响应</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">status_code</b>：错误状态码：404 不存在、400 请求不对、401 未认证</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">detail</b>：错误信息放 detail，响应体 {"detail": ...}，也可放结构化 dict</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 现在 `/agent` 已在抛 422（模型输出不合法、未知工具、工具执行失败），本节是把这套做法规范化：给每类错误加 `code`。
- 工具执行失败要分层：参数不对是 422，工具内部崩溃应记录日志并回 500 或专用业务码，不要一律压成 422。
- 将来接真实模型后，限流/配额用自定义异常映射 429，模型超时映射 504，前端按 code 提示重试。
- 类比 Spring：`@ControllerAdvice` + `@ExceptionHandler` 就是 exception_handler，`ResponseStatusException` 近似 HTTPException。

## 增补：一问一答（自测题）

1. `detail` 用 dict 比纯字符串好在哪？
   <details><summary>看答案</summary>
   带 `code` 等结构化字段，前端按码分发，不必解析中文文案。
   </details>
2. 自定义异常处理器解决什么问题？
   <details><summary>看答案</summary>
   业务层只抛领域异常，HTTP 状态码与格式在处理器一处统一映射，解耦且一致。
   </details>
3. 为什么未预料的 bug 不该捕获后回 200？
   <details><summary>看答案</summary>
   监控看不到错误、日志定位困难，等于把 bug 藏起来；应回 500 并记录。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**业务错误 raise HTTPException(status_code, detail)**。校验错误 422 框架自动给，自定义异常用 exception_handler。

## 延伸

错误格式一旦对外发布就别乱改，调用方都按它写了分支。
