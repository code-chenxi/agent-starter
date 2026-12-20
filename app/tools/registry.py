"""Typed tool registry and JSON-schema generation for model tool calls."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
import inspect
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
from app.tools.builtin import (
    calculator,
    convert_units,
    delete_record,
    make_todo,
    word_count,
)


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
    name: str
    description: str
    arguments_model: type[BaseModel]
    handler: Callable[..., str] | Callable[..., Awaitable[str]]
    requires_approval: bool = False
    side_effect: bool = False
    timeout_seconds: float | None = None

    def to_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.arguments_model.model_json_schema(),
        )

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
        validated = self._validate(arguments)
        timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        if timeout is not None and timeout <= 0:
            raise ValueError("timeout_seconds must be greater than zero")

        async def invoke() -> str:
            values = validated.model_dump()
            if inspect.iscoroutinefunction(self.handler):
                result = await self.handler(**values)
            else:
                result = await asyncio.to_thread(self.handler, **values)
                if inspect.isawaitable(result):
                    result = await result
            if not isinstance(result, str):
                raise ToolExecutionError(
                    f"tool did not return text: {self.name}"
                )
            return result

        if timeout is None:
            return await invoke()
        try:
            async with asyncio.timeout(timeout):
                return await invoke()
        except TimeoutError as exc:
            raise ToolTimeoutError(
                f"tool execution timed out: {self.name}"
            ) from exc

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

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool already registered: {spec.name}")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec:
        try:
            return self._tools[name]
        except KeyError:
            raise ToolNotFoundError(f"unknown tool: {name}") from None

    def names(self) -> list[str]:
        return sorted(self._tools)

    def schemas(self) -> list[ToolSchema]:
        return [self._tools[name].to_schema() for name in sorted(self._tools)]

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
