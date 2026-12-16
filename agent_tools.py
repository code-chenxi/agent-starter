"""Mock tool-calling Agent: no API key, stdlib only.
Run: python3 agent_tools.py
Try: calc 12*8+5   /   todo 明天下午3点开会   /   quit
"""
import ast, json, math, operator

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def calculator(expr: str) -> str:
    def ensure_finite(value):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite number")
        return value

    def ev(node):
        if isinstance(node, ast.Expression): return ev(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("only numbers")
            return ensure_finite(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return ensure_finite(OPS[type(node.op)](ev(node.left), ev(node.right)))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return ensure_finite(-ev(node.operand))
        raise ValueError("only + - * / and numbers")
    return str(ev(ast.parse(expr, mode="eval")))

def make_todo(text: str) -> str:
    return json.dumps({"task": text, "status": "pending"}, ensure_ascii=False)

TOOLS = {"calculator": calculator, "make_todo": make_todo}

def mock_llm(user_text: str) -> dict:
    """Stand-in for a real model: returns a tool call as structured JSON."""
    if user_text.startswith("calc "):
        return {"tool": "calculator", "args": {"expr": user_text[5:].strip()}}
    if user_text.startswith("todo "):
        return {"tool": "make_todo", "args": {"text": user_text[5:].strip()}}
    return {"tool": None, "args": {"reply": "试试 calc 12*8+5 或 todo 明天下午3点开会"}}

def run_once(user_text: str) -> str:
    call = mock_llm(user_text)
    if not call["tool"]:
        return call["args"]["reply"]
    fn = TOOLS.get(call["tool"])
    if fn is None:
        return f"未知工具: {call['tool']}"  # never trust model output blindly
    try:
        result = fn(**call["args"])
    except Exception as e:
        return f"工具执行失败，已兜底: {e}"
    return f"[{call['tool']}] {result}"

if __name__ == "__main__":
    print("mock Agent 就绪，输入 quit 退出")
    while True:
        try: line = input("> ").strip()
        except EOFError: break
        if line in ("quit", "exit", ""): break
        print(run_once(line))
