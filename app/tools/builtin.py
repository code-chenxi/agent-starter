"""Built-in tools and the deterministic offline model response."""

from __future__ import annotations

import ast
import json
import math
import operator
import re

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def calculator(expr: str) -> str:
    import math

    def ensure_finite(value: int | float) -> int | float:
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite number")
        return value

    def evaluate(node: ast.AST) -> int | float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(
                node.value, (int, float)
            ):
                raise ValueError("only numbers")
            return ensure_finite(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return ensure_finite(
                OPS[type(node.op)](evaluate(node.left), evaluate(node.right))
            )
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return ensure_finite(-evaluate(node.operand))
        raise ValueError("only + - * / and numbers")

    return str(evaluate(ast.parse(expr, mode="eval")))


def make_todo(text: str) -> str:
    return json.dumps({"task": text, "status": "pending"}, ensure_ascii=False)


def word_count(text: str) -> str:
    words = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", text)
    return json.dumps(
        {
            "words": len(words),
            "characters": len(text),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )


_LENGTH_TO_METERS = {"km": 1000.0, "m": 1.0, "cm": 0.01}
_MASS_TO_GRAMS = {"kg": 1000.0, "g": 1.0}


def convert_units(value: float, from_unit: str, to_unit: str) -> str:
    if from_unit in _LENGTH_TO_METERS and to_unit in _LENGTH_TO_METERS:
        converted = (
            value
            * _LENGTH_TO_METERS[from_unit]
            / _LENGTH_TO_METERS[to_unit]
        )
    elif from_unit in _MASS_TO_GRAMS and to_unit in _MASS_TO_GRAMS:
        converted = value * _MASS_TO_GRAMS[from_unit] / _MASS_TO_GRAMS[to_unit]
    elif from_unit in {"c", "f"} and to_unit in {"c", "f"}:
        celsius = value if from_unit == "c" else (value - 32.0) * 5.0 / 9.0
        converted = celsius if to_unit == "c" else celsius * 9.0 / 5.0 + 32.0
    else:
        raise ValueError("units must belong to the same measurement family")
    if not math.isfinite(converted):
        raise ValueError("conversion result must be finite")
    return f"{value:g} {from_unit} = {converted:g} {to_unit}"


def delete_record(record_id: str) -> str:
    """Simulated destructive action used to exercise approval safety."""
    return json.dumps(
        {"record_id": record_id, "deleted": True},
        ensure_ascii=False,
        separators=(",", ":"),
    )


TOOLS = {"calculator": calculator, "make_todo": make_todo}


def mock_llm(user_text: str) -> dict:
    """Deterministic stand-in for a model that returns a tool-call request."""
    if user_text.startswith("calc "):
        return {"tool": "calculator", "args": {"expr": user_text[5:].strip()}}
    if user_text.startswith("todo "):
        return {"tool": "make_todo", "args": {"text": user_text[5:].strip()}}
    return {
        "tool": None,
        "args": {"reply": "试试 calc 12*8+5 或 todo 明天下午3点开会"},
    }
