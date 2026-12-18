# 编辑器支持（清单 阶段2 37-editor-support）

官方：https://fastapi.tiangolo.com/advanced/editor-support/
示例：`examples/stage2/37_editor_support.py`

## 一句话
**类型注解写全，编辑器就能补全、跳转、标错；FastAPI 的设计就是为编辑器支持而生的。**

## 要点
- 接口参数、请求/响应模型、返回值都写注解：`body: AgentIn` 后 `body.` 自动补全字段，写错字段名当场标红。
- 配套工具：VS Code + Pylance（或 PyCharm），再加 mypy/pyright 做静态类型检查，保存即报。
- **注解不只是给编辑器**：同一份注解驱动运行时校验与 OpenAPI 文档，一处编写三处受益。
- 返回值注解或 response_model 二选一写清，出参结构才有提示与校验。
- 示例用 `get_type_hints` 自省注解，证明注解是运行时可读的真实信息，不是注释。

## 和本项目对照
本项目 app.py 注解基本齐全，openidea 里补全可用。后续加工具模型（32 节判别联合）、Settings（27 节）时保持注解完整，编辑器会在写代码时就拦住字段拼写、类型传反等低级错误，少跑几轮测试。

## 最小骨架
```python
@app.post("/agent", response_model=AgentOut)
def run_agent(body: AgentIn) -> AgentOut:
    return AgentOut(reply=body.text, tokens=len(body.text))
```

## 易错提醒
- 用裸 dict 传数据等于放弃编辑器支持，能建模就建模。
- 注解与实际返回不一致时，编辑器和校验会一起报错——这是好事，别绕过。

## 自测
1. 注解同时服务哪三件事？
2. 裸 dict 为什么伤编辑器支持？
3. get_type_hints 证明了什么？

<details><summary>答案</summary>

1. 编辑器补全/检查、运行时校验、OpenAPI 文档生成。
2. 没有字段与类型信息，编辑器无从补全和标错。
3. 注解是运行时可自省的真实元数据，不是注释。

</details>
