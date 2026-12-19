"""Built-in tools and the deterministic offline model response."""

from __future__ import annotations

import ast
import json
import operator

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
