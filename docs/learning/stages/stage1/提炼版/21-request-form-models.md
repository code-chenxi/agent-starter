# 表单模型（清单 阶段1 21-request-form-models）

提炼版。详细版见 `../详细版/21-request-form-models.md`。
配套代码：`examples/stage1/21_request_form_models.py`（TestClient 自测，直接运行；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-form-models/

## 一句话

**表单字段多了就收进 Pydantic 模型，用 `Annotated[模型, Form()]` 声明**，校验、默认值、文档都回到模型里统一管。

## 要点

- 写法核心：`data: Annotated[FeedbackForm, Form()]`，模型每个字段就是一个表单字段。
- 约束写在模型里：`Field(min_length=2)`、`Field(ge=1, le=5)`，与 JSON 请求体模型完全同一套。
- 默认值即可选字段，`list[str]` 字段收同名重复值（如 `tags=快&tags=准`）。
- **`extra="forbid"` 值得开**：多传未声明字段直接 422，字段名拼错（如 `scroe`）不会被静默吞掉。
- 与 JSON 模型的区别只在编码：表单值全是字符串再转换，`score="5"` 变 `5`、`remember="true"` 变 `True`。
- 模型可复用：同一个 `LoginForm` 可被多个接口共用，也能脱离 HTTP 单独做单元测试。
- 函数签名只剩一个参数，字段增删只动模型，不动签名，接口层更干净。
- 客户端发送不变：`data=` 传字典，列表值自动展开成同名多值。
- 嵌套模型在表单里基本用不了：表单是扁平键值，需要嵌套就改 JSON。

## 最小代码

```python
class FeedbackForm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=2, max_length=20)
    score: int = Field(ge=1, le=5)
    comment: str = ""

@app.post("/feedback")
def feedback(data: Annotated[FeedbackForm, Form()]):
    return data.model_dump()
```

## 项目对照（agent-starter）

- 将来登录接口的 `username/password` 用 `LoginForm` 模型收，比散字段好维护，也方便加「记住我」等字段。
- 若做无 JS 调试页提交 prompt，表单模型可与 `AgentRequest` 共用校验规则（如长度、去空白），避免两套标准。
- 类比 Spring：`@ModelAttribute` 绑定的表单对象就是这个角色，FastAPI 额外给了 Pydantic 校验。
- 判断标准：字段 ≤3 个散写 `Form()` 即可，更多或要复用就上模型。

## 自测题

1. 表单模型和 JSON 请求体模型，声明写法差在哪？
2. `extra="forbid"` 防的是什么问题？
3. 表单模型里能嵌套另一个模型吗，为什么？

<details><summary>答案</summary>

1. 表单模型要写 `Annotated[模型, Form()]`，JSON 模型直接写模型类型即可。
2. 多传/拼错字段名被静默忽略；开了之后直接 422 暴露问题。
3. 基本不能，表单编码是扁平键值，没有嵌套结构，复杂数据改 JSON。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/request-form-models/
查询参数、Cookie、请求头也有同样的模型化写法（07/15/16 节），思路一致。
