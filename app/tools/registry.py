"""Typed tool registry and JSON-schema generation for model tool calls."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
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
    handler: Callable[..., str]
    requires_approval: bool = False

    def to_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=self.arguments_model.model_json_schema(),
        )

    def execute(self, arguments: dict[str, Any]) -> str:
        try:
            validated = self.arguments_model.model_validate(arguments)
        except ValidationError as exc:
            raise ToolArgumentsError(f"invalid arguments for {self.name}") from exc
        return self.handler(**validated.model_dump())


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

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


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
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
        )
    )
    return registry
