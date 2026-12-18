"""阶段2 38-ai-development：把 OpenAPI schema 喂给 AI 当上下文（本地模拟）。

官方思路：类型+文档写全，AI 工具读 schema/代码生成更准的客户端与测试。
这里只生成一份精简上下文摘要并打印，没有调用任何大模型。
运行：.venv-learning/bin/python examples/stage2/38_ai_development.py
"""
import json

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Mock Agent", description="mock 工具调用 Agent")


class AgentIn(BaseModel):
    text: str = Field(description="用户输入，如 'calc 12*8+5'", examples=["calc 1+1"])


@app.post("/agent", summary="运行 Agent", operation_id="run_agent")
def run_agent(body: AgentIn):
    """把自然语言交给 mock 模型，返回工具调用结果。"""
    return {"reply": body.text}


def ai_context(spec: dict) -> str:
    lines = [f"API: {spec['info']['title']} - {spec['info'].get('description', '')}"]
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            lines.append(f"{method.upper()} {path} id={op.get('operationId')} "
                         f"summary={op.get('summary', '')}")
    return "\n".join(lines)


if __name__ == "__main__":
    ctx = ai_context(app.openapi())
    print(ctx)
    print("完整 schema 字节数:", len(json.dumps(app.openapi())))
    print("用法：把 /openapi.json 或上面摘要贴给 AI，让它生成客户端/测试，再人工审查")
