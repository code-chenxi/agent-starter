"""Typed tool registry and JSON-schema generation for model tool calls."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import copy
from dataclasses import dataclass
import inspect
import logging
import math
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from app.models.base import ToolSchema
from app.observability.context import get_request_id, get_task_id
from app.observability.logging import log_event
from app.tools.builtin import (
    calculator,
    convert_units,
    delete_record,
    make_todo,
    word_count,
)

logger = logging.getLogger(__name__)

# JSON-schema keys that describe how to call a tool and are safe to
# publish in a tool summary.  Everything else Pydantic emits --
# notably ``title`` (the argument-model class name and per-field
# titles derived from attribute names) -- is dropped, so a summary
# never reveals handler or model internals.  ``default`` is also
# excluded: it is not needed to construct a call, and a default
# value is exactly the kind of thing that could carry a credential
# or environment-specific value a listing should not echo.
_SCHEMA_SUMMARY_KEYS = frozenset(
    {
        "type",
        "description",
        "enum",
        "const",
        "format",
        "properties",
        "required",
        "additionalProperties",
        "items",
        "prefixItems",
        "anyOf",
        "oneOf",
        "allOf",
        "minLength",
        "maxLength",
        "pattern",
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "multipleOf",
        "minItems",
        "maxItems",
        "minProperties",
        "maxProperties",
    }
)


def _summarize_schema(schema: Any, renamed_defs: dict[str, str]) -> Any:
    """Return the publishable subset of a JSON schema.

    ``$ref``/``$defs`` are preserved (a recursive argument model
    cannot be inlined) but definition names are rewritten to
    neutral ``definition_N`` identifiers, because Pydantic names
    definitions after the model class.  A ``$ref`` pointing at an
    unknown definition is dropped rather than echoed.
    """
    if not isinstance(schema, dict):
        return schema
    summary: dict[str, Any] = {}
    for key, value in schema.items():
        if key == "$defs" and isinstance(value, dict):
            summary["$defs"] = {
                renamed_defs[name]: _summarize_schema(definition, renamed_defs)
                for name, definition in value.items()
                if name in renamed_defs
            }
        elif key == "$ref" and isinstance(value, str):
            prefix = "#/$defs/"
            if value.startswith(prefix) and value[len(prefix):] in renamed_defs:
                summary["$ref"] = prefix + renamed_defs[value[len(prefix):]]
        elif key == "properties" and isinstance(value, dict):
            summary[key] = {
                name: _summarize_schema(subschema, renamed_defs)
                for name, subschema in value.items()
            }
        elif key in {"items", "additionalProperties"} and isinstance(
            value, dict
        ):
            summary[key] = _summarize_schema(value, renamed_defs)
        elif key in {"prefixItems", "anyOf", "oneOf", "allOf"} and isinstance(
            value, list
        ):
            summary[key] = [
                _summarize_schema(subschema, renamed_defs)
                for subschema in value
            ]
        elif key in _SCHEMA_SUMMARY_KEYS:
            # Scalars, ``required`` name lists, and ``enum``/``const``
            # values are copied verbatim: they are call contract,
            # not schema structure to recurse into.
            summary[key] = copy.deepcopy(value)
    return summary


def summarize_parameters_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Summarize an argument model's JSON schema for publication."""
    defs = schema.get("$defs")
    renamed_defs = (
        {name: f"definition_{index}" for index, name in enumerate(defs)}
        if isinstance(defs, dict)
        else {}
    )
    summary = _summarize_schema(schema, renamed_defs)
    return summary if isinstance(summary, dict) else {}


class ToolError(Exception):
    """Base class for registry execution failures."""

    code = "TOOL_ERROR"


class ToolNotFoundError(ToolError):
    code = "TOOL_NOT_FOUND"


class ToolArgumentsError(ToolError):
    code = "TOOL_ARGUMENTS_INVALID"


class ToolExecutionError(ToolError):
    code = "TOOL_EXECUTION_FAILED"


class ToolTimeoutError(ToolExecutionError):
    code = "TOOL_TIMEOUT"


class CalculatorArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expr: str = Field(min_length=1, max_length=200)

    @field_validator("expr")
    @classmethod
    def expr_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("expr must not be blank")
        return value


class TodoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class WordCountArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("text must not be blank")
        return value


class ConvertArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    value: float
    from_unit: Literal["km", "m", "cm", "kg", "g", "c", "f"]
    to_unit: Literal["km", "m", "cm", "kg", "g", "c", "f"]

    @field_validator("value", mode="before")
    @classmethod
    def reject_bool_value(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("value must be a finite number")
        return value

    @model_validator(mode="after")
    def validate_unit_family(self) -> "ConvertArguments":
        length = {"km", "m", "cm"}
        mass = {"kg", "g"}
        temperature = {"c", "f"}
        pairs = (
            (self.from_unit in length, self.to_unit in length),
            (self.from_unit in mass, self.to_unit in mass),
            (self.from_unit in temperature, self.to_unit in temperature),
        )
        if not any(left and right for left, right in pairs):
            raise ValueError("units must belong to the same measurement family")
        if not math.isfinite(self.value):
            raise ValueError("value must be finite")
        return self


class DeleteRecordArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._-]+$")


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """One registered tool.

    A ``side_effect`` tool must also require human approval: only the
    approval path claims a persistent idempotency record, so a side
    effect executed directly in the agent loop could be repeated by a
    later step or retry with no deduplication.
    """

    name: str
    description: str
    arguments_model: type[BaseModel]
    handler: Callable[..., str] | Callable[..., Awaitable[str]]
    requires_approval: bool = False
    side_effect: bool = False
    timeout_seconds: float | None = None

    def __post_init__(self) -> None:
        if self.side_effect and not self.requires_approval:
            raise ValueError(
                f"side-effect tool must require approval: {self.name}"
            )

    def to_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.arguments_model.model_json_schema(),
        )

    def summary(self) -> dict[str, Any]:
        """Publishable description of this tool for ``GET /tools``.

        Name, description, the parameter-schema summary, and the
        approval/side-effect flags a caller needs before invoking
        the tool -- never the handler, the argument-model class,
        or the timeout configuration.  MCP-bridged tools are
        ordinary specs, so they summarize exactly as registered.
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": summarize_parameters_schema(
                self.arguments_model.model_json_schema()
            ),
            "requires_approval": self.requires_approval,
            "side_effect": self.side_effect,
        }

    def execute(self, arguments: dict[str, Any]) -> str:
        validated = self._validate(arguments)
        if inspect.iscoroutinefunction(self.handler):
            raise ToolExecutionError(
                f"async tool requires async execution: {self.name}"
            )
        return self.handler(**validated.model_dump())

    async def execute_async(
        self,
        arguments: dict[str, Any],
        *,
        timeout_seconds: float | None = None,
    ) -> str:
        """Execute the handler, bounding how long the caller waits.

        The timeout bounds the wait, not necessarily the work: an async
        handler is cancelled cooperatively, but a synchronous handler
        runs in a worker thread that neither timeout nor cancellation
        can terminate.  It keeps running after
        :class:`ToolTimeoutError` is raised and may still land its
        side effect, so a timed-out side effect has an unknown
        outcome rather than a known failure.  The late completion or
        failure of an abandoned thread is logged.
        """
        validated = self._validate(arguments)
        timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        if timeout is not None and timeout <= 0:
            raise ValueError("timeout_seconds must be greater than zero")

        values = validated.model_dump()
        if inspect.iscoroutinefunction(self.handler):
            result = await self._await_with_timeout(
                self.handler(**values),
                timeout,
            )
        else:
            result = await self._invoke_sync(values, timeout)
        if not isinstance(result, str):
            raise ToolExecutionError(
                f"tool did not return text: {self.name}"
            )
        return result

    async def _await_with_timeout(
        self,
        awaitable: Awaitable[Any],
        timeout: float | None,
    ) -> Any:
        if timeout is None:
            return await awaitable
        try:
            async with asyncio.timeout(timeout):
                return await awaitable
        except TimeoutError as exc:
            raise ToolTimeoutError(
                f"tool execution timed out: {self.name}"
            ) from exc

    async def _invoke_sync(
        self,
        values: dict[str, Any],
        timeout: float | None,
    ) -> Any:
        loop = asyncio.get_running_loop()
        deadline = None if timeout is None else loop.time() + timeout
        # Shield the thread task so that timeout or caller
        # cancellation abandons the wait explicitly instead of
        # pretending to cancel work that cannot be cancelled.
        thread_task = asyncio.ensure_future(
            asyncio.to_thread(self.handler, **values)
        )
        try:
            if deadline is None:
                result = await asyncio.shield(thread_task)
            else:
                result = await self._await_with_timeout(
                    asyncio.shield(thread_task),
                    max(deadline - loop.time(), 0.0),
                )
        except (ToolTimeoutError, asyncio.CancelledError):
            if not thread_task.done():
                # Capture the correlation ids now: by the time
                # the abandoned thread finishes, the request
                # context that bound them has been restored, and
                # the late completion would otherwise log with
                # no link back to the run that timed out.
                request_id = get_request_id()
                task_id = get_task_id()
                thread_task.add_done_callback(
                    lambda done: self._log_late_completion(
                        done,
                        request_id=request_id,
                        task_id=task_id,
                    )
                )
            raise
        if inspect.isawaitable(result):
            remaining = (
                None
                if deadline is None
                else max(deadline - loop.time(), 0.0)
            )
            result = await self._await_with_timeout(result, remaining)
        return result

    def _log_late_completion(
        self,
        task: "asyncio.Task[Any]",
        *,
        request_id: str | None = None,
        task_id: str | None = None,
    ) -> None:
        exception_type: str | None = None
        if task.cancelled():
            outcome = "cancelled"
        elif task.exception() is not None:
            # Retrieve the exception so it is not reported as never
            # retrieved; log only its type, never its message or the
            # handler result, which may carry sensitive content.
            outcome = "failed"
            exception_type = type(task.exception()).__name__
        else:
            outcome = "completed"
        log_event(
            logger,
            logging.WARNING,
            "tool.handler.late_completion",
            request_id=request_id,
            task_id=task_id,
            tool=self.name,
            outcome=outcome,
            exception_type=exception_type,
        )

    def validated_values(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Return the values the handler would receive for ``arguments``.

        Defaults are filled and validators applied, so two raw argument
        dicts that execute identically produce the same values.  Raises
        :class:`ToolArgumentsError` for invalid arguments.
        """
        return self._validate(arguments).model_dump()

    def _validate(self, arguments: dict[str, Any]) -> BaseModel:
        try:
            return self.arguments_model.model_validate(arguments)
        except ValidationError as exc:
            raise ToolArgumentsError(f"invalid arguments for {self.name}") from exc


class ToolRegistry:
    def __init__(self, *, default_timeout_seconds: float | None = 10.0) -> None:
        if (
            default_timeout_seconds is not None
            and default_timeout_seconds <= 0
        ):
            raise ValueError("default_timeout_seconds must be greater than zero")
        self._tools: dict[str, ToolSpec] = {}
        self.default_timeout_seconds = default_timeout_seconds
        # Shutdown hooks for resources behind tool handlers
        # (e.g. an MCP client's subprocess connection), keyed
        # for deduplication: registering the same resource twice
        # -- one MCP client bridged under two prefixes -- still
        # closes it exactly once.
        self._shutdown_hooks: dict[Any, Callable[[], Any]] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def register_many(self, specs: list[ToolSpec]) -> None:
        """Register a batch atomically.

        Every name is checked against the registry and against the
        rest of the batch before anything is added, so a conflicting
        batch leaves the registry exactly as it was instead of
        half-registered.
        """
        seen: set[str] = set()
        for spec in specs:
            if spec.name in self._tools or spec.name in seen:
                raise ValueError(f"tool already registered: {spec.name}")
            seen.add(spec.name)
        for spec in specs:
            self._tools[spec.name] = spec

    def add_shutdown_hook(
        self,
        hook: Callable[[], Any],
        *,
        key: Any = None,
    ) -> None:
        """Register ``hook`` to run once at registry shutdown.

        The hook may be sync or async.  ``key`` deduplicates:
        registering again under the same key is a no-op (the
        default key is the callable's identity, which does not
        deduplicate bound methods -- each attribute access
        creates a new object -- so resource owners pass a key
        naming the resource).  Hooks run in reverse
        registration order from :meth:`aclose`, after in-flight
        agent runs have drained or been cancelled.
        """
        self._shutdown_hooks.setdefault(
            id(hook) if key is None else key, hook
        )

    async def aclose(self) -> None:
        """Run shutdown hooks once, isolating each failure.

        A hook that raises (or hangs the close of one MCP
        subprocess) must not skip the remaining hooks or the
        caller's later resource closing, so failures are logged
        by exception type only and closing continues.  The hook
        list is cleared first, making aclose idempotent and
        re-entrant-safe.
        """
        hooks = list(self._shutdown_hooks.values())
        self._shutdown_hooks.clear()
        for hook in reversed(hooks):
            try:
                result = hook()
                if inspect.isawaitable(result):
                    await result
            except Exception as exc:
                log_event(
                    logger,
                    logging.WARNING,
                    "tool_registry.shutdown_hook.failed",
                    exception_type=type(exc).__name__,
                )

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError:
            raise ToolNotFoundError(f"unknown tool: {name}") from None

    def names(self) -> list[str]:
        return sorted(self._tools)

    def schemas(self) -> list[ToolSchema]:
        return [self._tools[name].to_schema() for name in sorted(self._tools)]

    def summaries(self) -> list[dict[str, Any]]:
        return [self._tools[name].summary() for name in sorted(self._tools)]

    def execute(self, name: str, arguments: dict[str, Any]) -> str:
        return self.get(name).execute(arguments)

    async def execute_async(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        timeout_seconds: float | None = None,
    ) -> str:
        spec = self.get(name)
        effective_timeout = timeout_seconds
        if effective_timeout is None:
            effective_timeout = (
                spec.timeout_seconds
                if spec.timeout_seconds is not None
                else self.default_timeout_seconds
            )
        return await spec.execute_async(
            arguments,
            timeout_seconds=effective_timeout,
        )


def build_default_registry(
    *,
    default_timeout_seconds: float | None = 10.0,
) -> ToolRegistry:
    registry = ToolRegistry(default_timeout_seconds=default_timeout_seconds)
    registry.register(
        ToolSpec(
            name="calculator",
            description="Safely evaluate a finite arithmetic expression (+, -, *, /).",
            arguments_model=CalculatorArguments,
            handler=calculator,
        )
    )
    registry.register(
        ToolSpec(
            name="make_todo",
            description="Create a pending todo item from text.",
            arguments_model=TodoArguments,
            handler=make_todo,
        )
    )
    registry.register(
        ToolSpec(
            name="word_count",
            description="Count words/characters in English or Chinese text.",
            arguments_model=WordCountArguments,
            handler=word_count,
        )
    )
    registry.register(
        ToolSpec(
            name="convert_units",
            description=(
                "Convert length, mass, or temperature values between compatible units."
            ),
            arguments_model=ConvertArguments,
            handler=convert_units,
        )
    )
    registry.register(
        ToolSpec(
            name="delete_record",
            description=(
                "Delete a stored record by ID. This simulated side effect requires "
                "explicit human approval."
            ),
            arguments_model=DeleteRecordArguments,
            handler=delete_record,
            requires_approval=True,
            side_effect=True,
        )
    )
    return registry
