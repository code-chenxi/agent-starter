"""Convert MCP JSON input schemas into strict Pydantic argument models."""

from __future__ import annotations

import re
from typing import Any, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, create_model

from app.mcp.client import McpProtocolError


def _model_name(raw: str) -> str:
    parts = re.split(r"[^A-Za-z0-9_]+", raw)
    candidate = "".join(part[:1].upper() + part[1:] for part in parts if part)
    if not candidate:
        candidate = "McpTool"
    if candidate[0].isdigit():
        candidate = f"Tool{candidate}"
    return f"{candidate}Arguments"


def _annotation(schema: dict[str, Any], name: str) -> Any:
    alternatives = schema.get("anyOf") or schema.get("oneOf")
    if isinstance(alternatives, list) and alternatives:
        variants = [
            option
            for option in alternatives
            if isinstance(option, dict) and option.get("type") != "null"
        ]
        nullable = len(variants) != len(alternatives)
        if len(variants) == 1:
            annotation = _annotation(variants[0], name)
        elif variants:
            annotation = Union[
                tuple(_annotation(option, f"{name}{index}") for index, option in enumerate(variants))
            ]
        else:
            annotation = Any
        return annotation | None if nullable else annotation

    enum = schema.get("enum")
    if isinstance(enum, list) and enum:
        if all(isinstance(item, (str, int, bool)) for item in enum):
            return Literal[tuple(enum)]
        raise McpProtocolError(f"MCP schema enum is unsupported for {name}")

    kind = schema.get("type")
    if isinstance(kind, list):
        non_null = [item for item in kind if item != "null"]
        if len(non_null) == 1:
            annotation = _annotation({**schema, "type": non_null[0]}, name)
            return annotation | None if "null" in kind else annotation
        return Any
    if kind == "string":
        return str
    if kind == "integer":
        return int
    if kind == "number":
        return float
    if kind == "boolean":
        return bool
    if kind == "array":
        items = schema.get("items")
        if not isinstance(items, dict):
            return list[Any]
        return list[_annotation(items, f"{name}Item")]
    if kind == "object":
        properties = schema.get("properties")
        if isinstance(properties, dict) and properties:
            return _object_model(properties, schema.get("required", []), name)
        return dict[str, Any]
    return Any


def _field(schema: dict[str, Any], required: bool) -> tuple[Any, Any]:
    annotation = _annotation(schema, str(schema.get("title") or "value"))
    constraints: dict[str, Any] = {}
    for source, target in (
        ("minLength", "min_length"),
        ("maxLength", "max_length"),
        ("minItems", "min_length"),
        ("maxItems", "max_length"),
        ("pattern", "pattern"),
        ("minimum", "ge"),
        ("maximum", "le"),
        ("exclusiveMinimum", "gt"),
        ("exclusiveMaximum", "lt"),
        ("multipleOf", "multiple_of"),
    ):
        if source in schema:
            constraints[target] = schema[source]
    if "description" in schema:
        constraints["description"] = str(schema["description"])

    if required:
        return annotation, Field(..., **constraints)
    if "default" in schema:
        return annotation, Field(schema["default"], **constraints)
    return annotation | None, Field(None, **constraints)


def _object_model(
    properties: dict[str, Any],
    required: list[Any],
    name: str,
) -> type[BaseModel]:
    required_names = {item for item in required if isinstance(item, str)}
    fields: dict[str, tuple[Any, Any]] = {}
    for field_name, field_schema in properties.items():
        if not isinstance(field_schema, dict):
            raise McpProtocolError(
                f"MCP schema property is invalid: {field_name}"
            )
        fields[field_name] = _field(
            field_schema,
            field_name in required_names,
        )
    return create_model(
        _model_name(name),
        __config__=ConfigDict(extra="forbid", strict=True),
        **fields,
    )


def build_arguments_model(
    tool_name: str,
    schema: dict[str, Any],
) -> type[BaseModel]:
    if schema.get("type") != "object":
        raise McpProtocolError(
            f"MCP tool schema must be an object: {tool_name}"
        )
    properties = schema.get("properties") or {}
    if not isinstance(properties, dict):
        raise McpProtocolError(f"MCP tool properties are invalid: {tool_name}")
    required = schema.get("required") or []
    if not isinstance(required, list):
        raise McpProtocolError(f"MCP tool required list is invalid: {tool_name}")
    return _object_model(properties, required, tool_name)
