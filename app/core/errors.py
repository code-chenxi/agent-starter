"""Stable public error descriptions for API boundaries."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException

from app.models.base import (
    ModelClientError,
    ModelConfigurationError,
    ModelContentFilteredError,
    ModelOutputTruncatedError,
    ModelProviderError,
    ModelResponseError,
    ModelResponseTooLargeError,
    ModelTimeoutError,
    ModelTransientError,
)
from app.tools.registry import (
    ToolArgumentsError,
    ToolNotFoundError,
)


@dataclass(frozen=True, slots=True)
class ErrorSpec:
    status_code: int
    code: str
    message: str

    def to_detail(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}

    def to_envelope(self, request_id: str) -> dict[str, dict[str, str]]:
        return {
            "error": {
                **self.to_detail(),
                "request_id": request_id,
            }
        }

    def to_http_exception(self) -> HTTPException:
        return HTTPException(
            status_code=self.status_code,
            detail=self.to_detail(),
        )


TOOL_NOT_FOUND = ErrorSpec(
    status_code=422,
    code="TOOL_NOT_FOUND",
    message="未知工具",
)
TOOL_ARGUMENTS_INVALID = ErrorSpec(
    status_code=422,
    code="TOOL_ARGUMENTS_INVALID",
    message="工具参数不合法",
)
TOOL_ARGUMENTS_TOO_LARGE = ErrorSpec(
    status_code=422,
    code="TOOL_ARGUMENTS_TOO_LARGE",
    message="工具参数过大，请缩减后重试",
)
TOOL_NOT_ALLOWED = ErrorSpec(
    status_code=422,
    code="TOOL_NOT_ALLOWED",
    message="当前任务不允许调用该工具",
)
TOOL_EXECUTION_FAILED = ErrorSpec(
    status_code=422,
    code="TOOL_EXECUTION_FAILED",
    message="工具执行失败，请检查输入后重试",
)
TOOL_TIMEOUT = ErrorSpec(
    status_code=504,
    code="TOOL_TIMEOUT",
    message="工具执行超时，请稍后重试",
)
TOOL_OPERATION_OUTCOME_UNKNOWN = ErrorSpec(
    status_code=504,
    code="TOOL_OPERATION_OUTCOME_UNKNOWN",
    message="工具执行未确认完成，副作用结果未知，请核实后勿直接重试",
)
AGENT_MAX_STEPS_EXCEEDED = ErrorSpec(
    status_code=422,
    code="AGENT_MAX_STEPS_EXCEEDED",
    message="Agent 达到最大执行步数",
)
UNAUTHORIZED = ErrorSpec(
    status_code=401,
    code="UNAUTHORIZED",
    message="未授权：需要有效的 API Token",
)
RATE_LIMITED = ErrorSpec(
    status_code=429,
    code="RATE_LIMITED",
    message="请求过于频繁，请稍后重试",
)
CONVERSATION_BUSY = ErrorSpec(
    status_code=409,
    code="CONVERSATION_BUSY",
    message="该会话已有未完成的任务，请先处理待审批操作或稍后再试",
)
CONVERSATION_NOT_FOUND = ErrorSpec(
    status_code=404,
    code="CONVERSATION_NOT_FOUND",
    message="会话不存在",
)
TASK_NOT_FOUND = ErrorSpec(
    status_code=404,
    code="TASK_NOT_FOUND",
    message="任务不存在",
)
APPROVAL_NOT_FOUND = ErrorSpec(
    status_code=404,
    code="APPROVAL_NOT_FOUND",
    message="审批请求不存在",
)
TOOL_APPROVAL_EXPIRED = ErrorSpec(
    status_code=409,
    code="TOOL_APPROVAL_EXPIRED",
    message="审批已过期，工具未执行，请重新发起",
)
PERSISTENCE_UNAVAILABLE = ErrorSpec(
    status_code=503,
    code="PERSISTENCE_ERROR",
    message="数据存储暂时不可用",
)
SERVICE_SHUTTING_DOWN = ErrorSpec(
    status_code=503,
    code="SERVICE_SHUTTING_DOWN",
    message="服务正在关闭，请稍后重试",
)
NOT_READY = ErrorSpec(
    status_code=503,
    code="NOT_READY",
    message="服务尚未就绪",
)
KNOWLEDGE_BASE_EMPTY = ErrorSpec(
    status_code=409,
    code="KNOWLEDGE_BASE_EMPTY",
    message="知识库为空或未找到可检索文档",
)
KNOWLEDGE_UNAVAILABLE = ErrorSpec(
    status_code=503,
    code="KNOWLEDGE_UNAVAILABLE",
    message="知识库文档暂时不可用",
)
MODEL_OUTPUT_INVALID = ErrorSpec(
    status_code=502,
    code="MODEL_OUTPUT_INVALID",
    message="模型输出结构不合法",
)
MODEL_OUTPUT_TRUNCATED = ErrorSpec(
    status_code=502,
    code="MODEL_OUTPUT_TRUNCATED",
    message="模型输出被截断，未生成完整回答，请重试或缩短输入",
)
MODEL_CONTENT_FILTERED = ErrorSpec(
    status_code=502,
    code="MODEL_CONTENT_FILTERED",
    message="模型输出被内容过滤拦截，未生成完整回答",
)
MODEL_RESPONSE_TOO_LARGE = ErrorSpec(
    status_code=502,
    code="MODEL_RESPONSE_TOO_LARGE",
    message="模型服务返回内容过大，已拒绝处理",
)
MODEL_TIMEOUT = ErrorSpec(
    status_code=504,
    code="MODEL_TIMEOUT",
    message="模型请求超时，请稍后重试",
)
MODEL_TRANSIENT = ErrorSpec(
    status_code=503,
    code="MODEL_PROVIDER_UNAVAILABLE",
    message="模型服务暂时不可用，请稍后重试",
)
MODEL_PROVIDER = ErrorSpec(
    status_code=502,
    code="MODEL_PROVIDER_ERROR",
    message="模型服务调用失败",
)
MODEL_CONFIGURATION = ErrorSpec(
    status_code=500,
    code="MODEL_CONFIGURATION_ERROR",
    message="模型配置无效",
)


def model_error_spec(error: ModelClientError) -> ErrorSpec:
    if isinstance(error, ModelTimeoutError):
        return MODEL_TIMEOUT
    if isinstance(error, ModelTransientError):
        return MODEL_TRANSIENT
    # Subclasses first: truncated/filtered keep their own codes
    # in both the HTTP envelope and the SSE error event.
    if isinstance(error, ModelOutputTruncatedError):
        return MODEL_OUTPUT_TRUNCATED
    if isinstance(error, ModelContentFilteredError):
        return MODEL_CONTENT_FILTERED
    if isinstance(error, ModelResponseTooLargeError):
        return MODEL_RESPONSE_TOO_LARGE
    if isinstance(error, ModelResponseError):
        return MODEL_OUTPUT_INVALID
    if isinstance(error, ModelConfigurationError):
        return MODEL_CONFIGURATION
    if isinstance(error, ModelProviderError):
        return MODEL_PROVIDER
    return MODEL_PROVIDER


def tool_error_spec(error: Exception) -> ErrorSpec | None:
    if isinstance(error, ToolNotFoundError):
        return TOOL_NOT_FOUND
    if isinstance(error, ToolArgumentsError):
        return TOOL_ARGUMENTS_INVALID
    return None


def agent_step_error_spec(error_code: str) -> ErrorSpec:
    return {
        "TOOL_NOT_FOUND": TOOL_NOT_FOUND,
        "TOOL_NOT_ALLOWED": TOOL_NOT_ALLOWED,
        "TOOL_ARGUMENTS_INVALID": TOOL_ARGUMENTS_INVALID,
        "TOOL_ARGUMENTS_TOO_LARGE": TOOL_ARGUMENTS_TOO_LARGE,
        "TOOL_EXECUTION_FAILED": TOOL_EXECUTION_FAILED,
        "TOOL_TIMEOUT": TOOL_TIMEOUT,
        "TOOL_OPERATION_OUTCOME_UNKNOWN": TOOL_OPERATION_OUTCOME_UNKNOWN,
        "TOOL_APPROVAL_EXPIRED": TOOL_APPROVAL_EXPIRED,
    }.get(error_code, TOOL_EXECUTION_FAILED)
