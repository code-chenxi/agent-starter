# 运行：python app-lab/12-api-versioning-errors/main.py
"""阶段 2 应用开发 · 12：接口版本与错误码规范（纯标准库等价演示）。

真实项目里：FastAPI 用 APIRouter(prefix="/api/v1") 分版本，
异常处理器（@app.exception_handler）统一把异常翻译成错误信封。
对应 Java 世界：Spring 的 @RestControllerAdvice + GlobalExceptionHandler、
统一响应体 Result<T> 与错误码枚举。这里演示三件事：
- ApiError + 错误码注册表   ≈ 业务异常枚举（code 稳定、message 可变）
- error_envelope()          ≈ 全局异常处理器的统一输出结构
- dispatch() 版本路由分发    ≈ /api/v1、/api/v2 两套 router 并存
铁律：code 是给程序判断的契约，上线后不改义、不复用；
message 是给人看的，可以改文案、做国际化。
"""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ErrorSpec:
    code: str              # 稳定错误码，如 "CONVERSATION_NOT_FOUND"
    http_status: int
    message: str           # 默认文案，可被具体场景覆盖


# 错误码注册表：全项目唯一出处。新增错误先在这里登记，
# 禁止在业务代码里随手拼字符串——那是错误码失控的开始。
ERRORS: dict[str, ErrorSpec] = {
    spec.code: spec for spec in [
        ErrorSpec("VALIDATION_ERROR", 422, "请求参数不合法"),
        ErrorSpec("UNAUTHORIZED", 401, "未登录或令牌失效"),
        ErrorSpec("FORBIDDEN", 403, "没有权限执行此操作"),
        ErrorSpec("CONVERSATION_NOT_FOUND", 404, "会话不存在"),
        ErrorSpec("RATE_LIMITED", 429, "请求过于频繁，请稍后再试"),
        ErrorSpec("IDEMPOTENCY_CONFLICT", 409, "幂等键与请求体不匹配"),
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


def error_envelope(exc: Exception, request_id: str) -> tuple[int, dict]:
    """把任意异常翻译成统一信封：(HTTP 状态码, 响应体)。

    未知异常一律兜底 INTERNAL_ERROR 且不泄漏内部细节（堆栈、
    SQL、文件路径只进日志，凭 request_id 关联排查）。
    """
    if isinstance(exc, ApiError):
        status, code, message, details = (
            exc.spec.http_status, exc.spec.code, exc.message, exc.details)
    else:
        spec = ERRORS["INTERNAL_ERROR"]
        status, code, message, details = (
            spec.http_status, spec.code, spec.message, {})
    return status, {
        "error": {"code": code, "message": message, "details": details},
        "request_id": request_id,
    }


def success_envelope(data: object, request_id: str) -> dict:
    """成功与失败同构：客户端只需一套解析逻辑。"""
    return {"data": data, "request_id": request_id}


# ---- 版本路由：同一资源 v1/v2 并存，旧版标弃用、给下线日期 ----
Handler = Callable[[dict], dict]
ROUTES: dict[tuple[str, str], Handler] = {}
DEPRECATED: dict[str, str] = {"v1": "2027-06-01"}   # 版本 -> 下线日期


def route(version: str, path: str) -> Callable[[Handler], Handler]:
    def register(handler: Handler) -> Handler:
        ROUTES[(version, path)] = handler
        return handler
    return register


@route("v1", "/conversations/{id}")
def get_conversation_v1(params: dict) -> dict:
    # v1 字段名是 title；v2 改名 name 并新增 message_count，
    # 这是破坏性变更，所以新开 v2 而不是原地改 v1。
    if params["id"] != "c1":
        raise ApiError("CONVERSATION_NOT_FOUND")
    return {"id": "c1", "title": "示例会话"}


@route("v2", "/conversations/{id}")
def get_conversation_v2(params: dict) -> dict:
    if params["id"] != "c1":
        raise ApiError("CONVERSATION_NOT_FOUND",
                       details={"conversation_id": params["id"]})
    return {"id": "c1", "name": "示例会话", "message_count": 3}


def dispatch(version: str, path: str, params: dict,
             request_id: str) -> tuple[int, dict, dict]:
    """按 (版本, 路径) 分发，返回 (状态码, 信封, 响应头)。

    旧版本响应带 Deprecation/Sunset 头，提前通知客户端迁移；
    不存在的版本走统一错误信封，而不是框架默认的 HTML 404。
    """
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


def main() -> None:
    # v1/v2 同资源不同结构并存；v1 带弃用头
    status, body, headers = dispatch(
        "v1", "/conversations/{id}", {"id": "c1"}, "req-1")
    assert status == 200 and body["data"]["title"] == "示例会话"
    assert headers == {"Deprecation": "true", "Sunset": "2027-06-01"}
    status, body, headers = dispatch(
        "v2", "/conversations/{id}", {"id": "c1"}, "req-2")
    assert body["data"] == {"id": "c1", "name": "示例会话",
                            "message_count": 3}
    assert headers == {}                       # 当前版本无弃用头

    # 业务错误：状态码、错误码、details、request_id 齐全
    status, body, _ = dispatch(
        "v2", "/conversations/{id}", {"id": "nope"}, "req-3")
    assert status == 404
    assert body["error"]["code"] == "CONVERSATION_NOT_FOUND"
    assert body["error"]["details"] == {"conversation_id": "nope"}
    assert body["request_id"] == "req-3"

    # 不存在的版本：统一信封，不泄漏框架默认页
    status, body, _ = dispatch("v9", "/conversations/{id}",
                               {"id": "c1"}, "req-4")
    assert status == 404
    assert body["error"]["code"] == "VERSION_NOT_SUPPORTED"

    # 未知异常兜底：500 + 通用文案，内部细节不进响应
    status, body = error_envelope(
        RuntimeError("sqlite3.OperationalError: /data/agent.db locked"),
        "req-5")
    assert status == 500 and body["error"]["code"] == "INTERNAL_ERROR"
    assert "agent.db" not in str(body)

    # 未注册错误码在构造时就被拦下，逼开发者先登记再使用
    try:
        ApiError("SOME_RANDOM_ERROR")
        raise AssertionError("未注册错误码应被拒绝")
    except ValueError:
        pass

    print("断言通过：v1/v2 并存与弃用头、统一错误信封、"
          "未知异常兜底不泄漏、错误码注册表约束")
    print("对照项目：app/core/errors.py 与 app/core/error_handlers.py；"
          "版本前缀在 app/api/ 的 router 上")


if __name__ == "__main__":
    main()
