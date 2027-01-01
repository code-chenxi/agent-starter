# 12 接口版本与错误码规范

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套参考：`app-lab/12-api-versioning-errors/main.py`（纯标准库，`python app-lab/12-api-versioning-errors/main.py`）。项目落点：`app/core/errors.py` 与 `app/core/error_handlers.py` 已有错误信封雏形，本篇把它规范化；版本前缀在 `app/api/` 的 router 上统一。

> 接口一旦有客户端依赖，就从「代码」变成「契约」：字段改名、错误格式变化都会打挂客户端。版本管理与错误码规范解决的就是契约如何演进而不破裂：什么变更算破坏性、旧版本怎么退场、错误怎么让客户端能编程处理而不是解析文案。本篇把这两件事定成可执行的规范。

## 目标

- 能判断一个接口变更是否破坏性，知道哪些可以原地改、哪些必须新开版本；
- 版本策略定版：URL 前缀版本、旧版本弃用通知与下线流程；
- 错误信封统一：成功与失败同构，客户端一套解析逻辑；
- 错误码注册表管理：code 稳定不复用、message 可变、新增先登记；
- 未知异常兜底不泄漏内部细节，request_id 贯穿日志与响应。

## 必要概念

### 什么变更算破坏性

判断标准只有一条：**已上线的客户端不改代码，会不会坏**。据此分类：

| 变更 | 破坏性 | 说明 |
| --- | --- | --- |
| 响应新增字段 | 否 | 客户端忽略未知字段即可（前提是客户端真这么写） |
| 请求新增可选参数 | 否 | 旧客户端不传，走默认值 |
| 新增接口/新增错误码 | 否 | 旧客户端不会调到 |
| 删除/改名字段 | **是** | 客户端读不到或读错 |
| 字段类型变化（string→int） | **是** | 解析直接失败 |
| 必填参数新增 | **是** | 旧客户端请求被拒 |
| 语义变化（同字段含义变了） | **是** | 最阴险：不报错但结果错 |
| 错误码改义/删除 | **是** | 客户端的分支逻辑失效 |
| 枚举新增值 | 视情况 | 客户端 switch 没 default 分支就会炸 |

非破坏性变更原地做，破坏性变更新开版本。还有一条纪律：**响应字段只增不删**的心智模型要从第一天建立，字段命名一次想清楚（`created_at` 还是 `create_time`、时间用 ISO 字符串还是时间戳），这些小事在没有客户端时免费，有了客户端后每个都要走版本流程。

### 版本策略：URL 前缀与退场流程

版本放哪有三种主流：URL 路径（`/api/v1/...`）、请求头（`Accept: application/vnd.xxx.v2+json`）、查询参数。URL 前缀最直白：路由一眼可见、日志好统计、缓存友好，FastAPI 用 `APIRouter(prefix="/api/v1")` 天然支持，本项目选它。请求头版本更「REST 纯粹」但调试与统计都别扭，查询参数容易被客户端漏传。

新开版本不等于复制整个 API：只有破坏性变更的资源出 v2，其余继续 v1，路由层按版本分发（lab 的 `dispatch` 演示的正是 (版本, 路径) 分发）。旧版本退场走三步：

1. **标记弃用**：旧版本响应带 `Deprecation: true` 与 `Sunset: <下线日期>` 头（lab 里 v1 响应就带这两个头），文档同步标注；
2. **观察流量**：按版本统计调用量，确认旧版本流量归零或只剩可通知的客户端；
3. **下线**：到期移除旧版本路由，请求落到统一错误信封（`VERSION_NOT_SUPPORTED`），而不是框架默认的 HTML 404。

没有退场流程的版本管理会变成版本博物馆：v1 到 v7 全活着，每个 bug 修七遍。定版时就写明每个版本支持多久（如新版本发布后旧版再支持 6 个月）。

### 错误信封：成功失败同构

所有响应一个形状，客户端只需一套解析：

```json
// 成功
{"data": {...}, "request_id": "req-..."}
// 失败
{"error": {"code": "CONVERSATION_NOT_FOUND", "message": "会话不存在", "details": {...}}, "request_id": "req-..."}
```

三个字段各司其职：`code` 给程序判断分支（稳定契约），`message` 给人看（可改文案、可国际化，客户端**不许**靠解析 message 做逻辑），`details` 放结构化补充（如哪个字段校验失败、冲突的资源 id）。`request_id` 成功失败都带，用户报障时凭它在日志里定位全链路。

HTTP 状态码与错误码是两层：状态码给通用基础设施（网关、监控、重试策略）看大类，错误码给业务客户端看具体原因。同一个 404 下可以有 `CONVERSATION_NOT_FOUND` 与 `VERSION_NOT_SUPPORTED` 两个码；同一个业务错误不要在不同接口返回不同状态码。

### 错误码注册表

错误码失控的典型过程：每个开发者随手拼字符串，半年后出现 `NOT_FOUND`、`not_found`、`ERR_404`、`CONVERSATION_NOT_EXIST` 四种写法指同一件事，客户端无所适从。对策是注册表：全项目唯一出处登记每个错误码的 code、HTTP 状态、默认文案，业务代码只能引用已登记的码——lab 里 `ApiError` 构造时校验未注册码直接抛错，把纪律做进代码而不是靠自觉。

注册表规范四条：

1. **命名**：大写蛇形，`名词_问题` 形状（`CONVERSATION_NOT_FOUND`、`RATE_LIMITED`、`IDEMPOTENCY_CONFLICT`），不带数字编号（数字码可读性差、易撞）；
2. **稳定**：上线后 code 不改义、不删除、不复用给别的错误；要废弃就标记弃用、保留登记；
3. **粒度**：客户端需要分支处理的才单独成码；只给人看的区别用 message 区分，别为每句话造一个码；
4. **新增流程**：先登记（code/状态/文案）再使用，评审时看新码是否与已有码重复。

### 异常翻译层与兜底

业务代码抛带错误码的业务异常（lab 的 `ApiError`），全局异常处理器统一翻译成信封——FastAPI 的 `@app.exception_handler`，项目里在 `app/core/error_handlers.py`。路由层不写 try/except 拼错误响应，业务层不感知 HTTP 状态码，两边靠错误码解耦。

未知异常（bug、数据库锁、空指针）一律兜底 500 + `INTERNAL_ERROR` + 通用文案，**内部细节绝不进响应**：堆栈、SQL、文件路径、连接串泄漏是信息安全事故（lab 断言了异常信息里的数据库路径不出现在响应中）。细节进日志并带 request_id，排查靠它。参数校验失败（FastAPI/Pydantic 的 422）也要翻译进同一信封，details 里带字段级错误，别让框架默认格式成为第二套错误形状。

### 与 Spring 对照

| 概念 | FastAPI（本项目） | Spring |
| --- | --- | --- |
| 统一响应体 | 信封 dict / Pydantic 模型 | `Result<T>` 泛型包装类 |
| 全局异常处理 | `@app.exception_handler` | `@RestControllerAdvice` + `@ExceptionHandler`（GlobalExceptionHandler） |
| 错误码 | 注册表 dict + `ApiError` | 错误码枚举类（code/message/httpStatus） |
| 参数校验错误 | `RequestValidationError` 处理器翻译 | `MethodArgumentNotValidException` 处理器翻译 |
| 版本路由 | `APIRouter(prefix="/api/v1")` | `@RequestMapping("/api/v1")`，或 Spring 6 的 API versioning 支持 |
| 弃用通知 | 响应头 Deprecation/Sunset 自己加 | 同样自己加（拦截器统一处理） |

Java 项目里 GlobalExceptionHandler + Result<T> + 错误码枚举是标配三件套，本篇的注册表+信封+异常翻译与之完全对应。差异在框架默认行为：Spring 的默认错误响应（BasicErrorController）与 FastAPI 的默认 422 格式都需要被自己的处理器覆盖，别让默认格式漏到客户端。

<details class="fold-quote"><summary>补充：内部接口要不要版本管理</summary>

> 只有自家前端调用的内部接口，版本管理的收益小、成本实：前后端同仓库同部署时，破坏性变更两边一起改一起上即可，不必维护双版本。但错误信封与错误码规范仍然值得，因为前端分支逻辑同样依赖它。判断线是「客户端是否与服务端独立发布」：独立发布（移动端、第三方接入）必须版本管理；同批发布可以轻装，但要清楚哪天接入独立客户端时补课的成本。

</details>

<details class="fold-quote"><summary>补充：分页、限流、幂等与本篇的接口形状汇总</summary>

> 08/11/12 三篇的接口约定拼起来是一份完整的接口规范：列表响应 items + 分页元信息（08），被限流 429 + Retry-After + `RATE_LIMITED`（11），写接口支持 Idempotency-Key、同键异体 409 `IDEMPOTENCY_CONFLICT`（11），所有响应同构信封 + request_id、错误码查注册表（12），破坏性变更新开版本、旧版带 Sunset 头退场（12）。把这份汇总写成项目接口规范文档，新接口照着套，评审照着查。

</details>

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例**：`python app-lab/12-api-versioning-errors/main.py`，确认 v1/v2 并存与弃用头、统一错误信封、未知异常兜底不泄漏、未注册错误码被拒四组断言都过。
2. **盘点现有错误形状**：读 `app/core/errors.py` 与 `app/core/error_handlers.py`，列出项目现在所有错误响应长什么样、有没有漏网的框架默认格式（404/422），与本篇信封对齐。
3. **建错误码注册表**：把现有错误码收进注册表（code/状态/默认文案），业务异常构造时校验已登记；grep 全项目确认没有注册表外的错误码字符串。
4. **统一异常翻译**：业务异常、校验失败（422）、未知异常三类都经全局处理器出信封；未知异常只回 `INTERNAL_ERROR` 通用文案，细节进日志带 request_id。
5. **版本前缀定版**：确认 `app/api/` 路由统一 `/api/v1` 前缀；挑一个字段做演练——假设要改名，写出 v2 路由与 v1 并存、v1 带 Deprecation/Sunset 头的最小实现（可只在测试里验证，不必真上线）。
6. **写接口规范文档**：把信封形状、错误码表、版本与退场规则、分页/限流/幂等约定汇总成一页文档放仓库，注明新接口照此套、评审照此查。
7. **补测试**：在 `tests/` 覆盖：业务错误信封字段齐全、校验失败进信封、未知异常 500 不泄漏内部信息、不存在的版本返回 `VERSION_NOT_SUPPORTED`、旧版本响应带弃用头。

## 代码示例

配套示例 `app-lab/12-api-versioning-errors/main.py` 节选——错误码注册表与业务异常：

```python
ERRORS: dict[str, ErrorSpec] = {
    spec.code: spec for spec in [
        ErrorSpec("VALIDATION_ERROR", 422, "请求参数不合法"),
        ErrorSpec("UNAUTHORIZED", 401, "未登录或令牌失效"),
        ErrorSpec("CONVERSATION_NOT_FOUND", 404, "会话不存在"),
        ErrorSpec("RATE_LIMITED", 429, "请求过于频繁，请稍后再试"),
        ErrorSpec("VERSION_NOT_SUPPORTED", 404, "接口版本不存在或已下线"),
        ErrorSpec("INTERNAL_ERROR", 500, "服务器内部错误"),
    ]
}


class ApiError(Exception):
    """业务异常：只带错误码与可选细节，HTTP 翻译在信封层做。"""

    def __init__(self, code: str, message: str | None = None,
                 details: dict | None = None):
        if code not in ERRORS:
            raise ValueError(f"未注册的错误码：{code}（先去注册表登记）")
        self.spec = ERRORS[code]
        self.message = message or self.spec.message
        self.details = details or {}
        super().__init__(self.message)
```

版本分发与弃用头：

```python
def dispatch(version: str, path: str, params: dict,
             request_id: str) -> tuple[int, dict, dict]:
    """按 (版本, 路径) 分发，返回 (状态码, 信封, 响应头)。"""
    headers: dict[str, str] = {}
    if version in DEPRECATED:
        headers["Deprecation"] = "true"
        headers["Sunset"] = DEPRECATED[version]
    handler = ROUTES.get((version, path))
    try:
        if handler is None:
            raise ApiError("VERSION_NOT_SUPPORTED",
                           details={"version": version, "path": path})
        return 200, success_envelope(handler(params), request_id), headers
    except Exception as exc:
        status, body = error_envelope(exc, request_id)
        return status, body, headers
```

## 验收标准

- [ ] 参考示例断言全过，能判断给定变更是否破坏性（删字段/改类型/语义变化/新增可选参数等）；
- [ ] 错误信封全项目统一：成功失败同构、request_id 必带，框架默认错误格式无漏网；
- [ ] 错误码注册表落地：全项目错误码只出自注册表，未注册码构造即报错；
- [ ] 未知异常兜底 500 + 通用文案，响应不含堆栈/SQL/路径，日志带 request_id 可定位；
- [ ] 路由统一版本前缀，旧版本弃用头与下线流程有演练或文档；
- [ ] 接口规范文档成文：信封、错误码表、版本规则、分页/限流/幂等约定一页汇总；
- [ ] 测试覆盖业务错误信封、校验失败、未知异常不泄漏、未知版本、弃用头，全部通过。

## 常见坑

- **客户端解析 message 做逻辑**：文案一改客户端就坏；分支只认 code，message 只给人看。
- **错误码随手拼字符串**：同义多码、客户端无所适从；注册表唯一出处、构造校验。
- **错误码改义或复用**：旧客户端分支逻辑悄悄失效；上线后只增不改、废弃保留登记。
- **未知异常把堆栈回给客户端**：信息泄漏；兜底通用文案，细节进日志凭 request_id 查。
- **框架默认错误格式漏网**：422/404 两种形状客户端要写两套解析；全局处理器全覆盖。
- **破坏性变更原地改**：字段改名直接上线打挂旧客户端；新开版本、旧版走退场流程。
- **新版本复制整个 API**：维护成本翻倍；只有破坏性变更的资源出新版。
- **旧版本永不下线**：版本博物馆，每个 bug 修多遍；定版时写明支持周期与 Sunset 日期。
- **同错误不同状态码**：监控与重试策略被误导；状态码在注册表里与错误码绑定。
- **语义变化不算变更**：字段没改名但含义变了最阴险；按破坏性变更走版本流程。
