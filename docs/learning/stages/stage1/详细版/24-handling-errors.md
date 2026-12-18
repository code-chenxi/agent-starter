# 错误处理（清单 阶段1 24-handling-errors）⭐

详细版。提炼版见 `../提炼版/24-handling-errors.md`。
配套代码：`examples/stage1/24_handling_errors.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/handling-errors/

## 学习目标

- 会用 `HTTPException` 抛带结构化 detail 与 headers 的错误。
- 会用自定义异常 + 处理器把领域错误统一映射成 HTTP 响应。
- 能覆盖校验错误格式，并为 agent-starter 设计错误码分工。

## 1. HTTPException：业务错误的标准抛法

```python
@app.get("/tools/{name}")
def get_tool(name: str):
    if name not in TOOLS:
        raise HTTPException(status_code=404, detail=f"未知工具: {name}")
    return {"name": name, "desc": TOOLS[name]}
```

- 抛出后框架立即中断处理，响应体固定为 `{"detail": ...}`，状态码取 `status_code`。
- 它是异常不是返回值：深层函数里也能抛，不必层层 return 错误码，调用链自动短路。
- 类比 Spring：近似 `ResponseStatusException`；而统一处理则对应 `@ControllerAdvice`（见第 3 节）。

## 2. detail 结构化与 headers

```python
raise HTTPException(status_code=422, detail={
    "code": "unknown_tool", "tool": tool, "available": sorted(TOOLS)})

raise HTTPException(status_code=401, detail="未登录",
                    headers={"WWW-Authenticate": "Bearer"})
```

- `detail` 是 dict 时响应为 `{"detail": {...}}`。**给前端分发靠 `code` 字段**，不要让前端匹配中文文案——文案一改版全崩。
- 附带上下文（如可用工具列表）能让调用方自助纠错，少一轮往返。
- `headers` 用于规范要求的响应头：401 的 `WWW-Authenticate`、429 的 `Retry-After`、405 的 `Allow` 等。
- detail 里只放可公开信息：堆栈、SQL、文件路径、密钥片段绝不进去，内部细节进日志。

## 3. 自定义异常 + 处理器

业务层不该到处写 HTTP 状态码。定义领域异常，在一处映射：

```python
class QuotaExceeded(Exception):
    def __init__(self, limit: int):
        self.limit = limit

@app.exception_handler(QuotaExceeded)
async def quota_handler(request: Request, exc: QuotaExceeded):
    return JSONResponse(status_code=429, content={
        "detail": f"今日配额已用完（上限 {exc.limit} 次）",
        "code": "quota_exceeded"})

@app.get("/quota-demo")
def quota_demo():
    raise QuotaExceeded(limit=100)
```

- 业务代码抛 `QuotaExceeded`，处理器决定状态码与格式；改格式只改一处。
- 处理器签名 `(request, exc)`，返回任意 Response；可按异常类型注册多个，更具体的子类优先匹配。
- 适合：配额/限流（429）、资源冲突（409）、下游超时（504）等有明确领域含义的错误。
- 简单的一次性 404 直接抛 HTTPException 即可，不必为每个错误都建异常类——**重复出现或跨层抛的才值得建模**。

## 4. 覆盖校验错误格式

参数校验失败默认回 422，detail 是错误列表（每项含 loc/msg/type）。若全站错误信封另有规范，可注册处理器覆盖：

```python
@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={
        "detail": "参数校验失败", "code": "validation_error",
        "errors": [{"field": ".".join(str(p) for p in e["loc"]),
                    "msg": e["msg"]} for e in exc.errors()]})
```

- `exc.errors()` 给结构化错误，`loc` 指明位置（body/query/path + 字段名），转换时保留字段信息，别只回一句「参数错误」。
- 覆盖后所有接口校验错误统一格式；但默认格式本身够用，**没有统一信封需求就别覆盖**，少一层维护。
- 注意状态码保持 422，不要改成 400 造成与文档不一致，除非全站约定如此。

## 5. 错误码分工速查

- 400 请求本身畸形；401 没认证；403 已认证没权限；404 找不到；409 状态冲突（如重复创建）；422 参数校验或语义不合法；429 限流/配额；500 未预料 bug；502/504 下游故障/超时。
- **未预料异常不要兜成 200**：框架默认回 500，配合日志定位；TestClient 默认 `raise_server_exceptions=True` 会把异常抛进测试，想断言 500 响应要关掉它。

## 6. 落到 agent-starter ⭐

当前 `app.py` 三处抛 422：模型输出结构不合法、未知工具、工具执行失败。按本节规范化：

- 每类加 `code`：`invalid_model_output`、`unknown_tool`（附可用工具列表）、`tool_execution_failed`，前端按码提示。
- 工具执行失败再分层：参数类型/取值问题 422；工具内部未预料崩溃记录日志回 500（或专用业务码），别把服务端 bug 伪装成调用方错误。
- 接真实模型后新增：配额异常 → 429 带 `Retry-After`，模型调用超时 → 504，模型返回不可解析 → 502 或 422，按「谁的错」选码。
- 错误格式定版后写进测试断言（code 与状态码），防止重构时悄悄漂移。

## 7. 常见坑

- **detail 写中文文案让前端匹配**：改文案即崩，用 code 分发。
- **捕获 Exception 回 200**：错误被藏，监控与日志全瞎。
- **detail 泄露内部细节**：堆栈、SQL、路径进响应是安全问题。
- **401 不带 WWW-Authenticate**：规范要求，客户端与文档工具靠它识别认证方式。
- **覆盖校验格式时丢字段信息**：只回「参数错误」会让调用方无从下手。
- **为每个 404 建异常类**：过度建模；跨层重复出现的领域错误才建。

## 本章自检

- [ ] 能写出带 dict detail 与 headers 的 HTTPException。
- [ ] 能定义领域异常并注册处理器映射状态码。
- [ ] 能说清 agent-starter 三类 422 的 code 设计与分层。
- [ ] 运行示例，确认 404/422/429/校验信封/401 五处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/handling-errors/
