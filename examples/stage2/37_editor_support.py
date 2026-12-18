"""阶段2 37-editor-support：类型注解就是给编辑器的说明书。

注解写全，VS Code/PyCharm 才能补全、跳转、报类型错；运行时也能自省。
运行：.venv-learning/bin/python examples/stage2/37_editor_support.py
"""
from typing import Annotated, get_type_hints

from fastapi import FastAPI, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel


class AgentIn(BaseModel):
    text: str
    temperature: float = 0.7


class AgentOut(BaseModel):
    reply: str
    tokens: int


app = FastAPI()


@app.post("/agent", response_model=AgentOut)
def run_agent(body: AgentIn, stream: Annotated[bool, Query()] = False) -> AgentOut:
    # 编辑器里 body. 会补全 text/temperature；写错字段名当场标红
    return AgentOut(reply=body.text, tokens=len(body.text))


if __name__ == "__main__":
    print("函数注解自省:", get_type_hints(run_agent))
    print(TestClient(app).post("/agent", json={"text": "hi"}).json())
    print("配套：装 Pylance/mypy 后，注解错误在保存时就能发现，不用等运行")
