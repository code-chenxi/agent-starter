# 响应模型（清单 阶段1 17-response-model） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/response-model/

响应模型决定「出去什么」：声明返回结构，FastAPI 按它过滤、校验、生成文档。内部对象多带密码字段也不会泄露，前提是响应模型里没写它。

## 核心要点

- **两种声明方式**：装饰器 `response_model=UserOut`，或函数返回注解 `-> UserOut`；新版推荐返回注解，编辑器也能检查。
- **过滤是核心价值**：函数返回含 password 的 dict/对象，响应模型没声明 password 就不会出现在 JSON 里，防敏感字段泄露。
- **响应也会被校验**：返回数据不符合响应模型（如缺字段、类型错）会 500 而不是把坏数据发出去——这是保护调用方。
- **`response_model_exclude_unset=True`** 只输出显式赋值的字段，适合 PATCH 后返回部分对象；另有 exclude_defaults、exclude_none。
- **列表响应用 `list[UserOut]`**；多形态响应用 Union（如 `Cat | Dog`），按字段匹配对应模型。
- **请求模型与响应模型要分开**：入参含密码、出参不含，是两个模型，不要共用一个图省事。
- **响应模型进 OpenAPI**：调用方在 /docs 就能看到准确返回结构，不用猜字段。

## 最小示例

```python
from pydantic import BaseModel

class UserIn(BaseModel):
    name: str
    password: str

class UserOut(BaseModel):
    name: str

@app.post("/users", response_model=UserOut)
def create_user(user: UserIn):
    return user  # password 被响应模型过滤掉
```

完整可运行示例：`examples/stage1/17_response_model.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- /agent 的响应应声明 AgentResponse 模型（tool/args/result），内部调试字段不会误发给调用方。
- 以后用户体系里密码、API Key 只进请求模型，响应模型绝不声明，这是防泄露的硬规矩。
- health 接口也可声明响应模型，让监控方有稳定契约。

## 自测题

1. 返回对象含 password 但响应模型没声明，会泄露吗？
   <details><summary>看答案</summary>
   不会，响应按模型过滤，未声明字段不输出。
   </details>
2. 响应数据不符合响应模型会怎样？
   <details><summary>看答案</summary>
   500 错误，坏数据不会发给调用方。
   </details>
3. 请求与响应为什么分两个模型？
   <details><summary>看答案</summary>
   入参含敏感/可写字段，出参只含可公开字段，职责与安全边界不同。
   </details>
