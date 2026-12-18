# Schema 示例数据（清单 阶段1 11-schema-extra-example）

官方链接：https://fastapi.tiangolo.com/tutorial/schema-extra-example/

给模型和参数配示例数据，/docs 里就能一键填充试调，调用方照着改。示例分三层：字段级、模型级、参数级。

## 核心要点

- **字段级示例**：`Field(examples=['calc 1+1'])`，单个字段的示例值（第9节已见）。
- **模型级示例**：`model_config = ConfigDict(json_schema_extra={'examples': [{...完整对象...}]})`，给整个请求体一个可填充的样例。
- **参数级多示例**：Query/Body 的 `openapi_examples` 可给多个带名字和说明的示例，如「正常请求」「带温度」两套。
- **示例只进文档不参与校验**：示例写错类型也不会让接口报错，但会误导调用方，要保证示例本身合法。
- **示例即活文档**：给 /agent 配一个 calc 示例，别人打开 /docs 点 Try it out 就能跑通，比写十行说明强。
- **敏感数据别进示例**：示例会出现在公开的 openapi.json 里，不要放真密钥、真用户数据。

## 最小示例

```python
from pydantic import BaseModel, ConfigDict, Field

class AgentRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"text": "calc 12*8+5", "temperature": 0.7}]})
    text: str = Field(min_length=1, max_length=500)
    temperature: float = Field(0.7, ge=0, le=2)
```

完整可运行示例：`examples/stage1/11_schema_extra_example.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 给 AgentRequest 配 calc 示例后，/docs 试调零门槛，演示项目时直接点。
- 以后工具参数模型各配一个示例，等于给每个工具写了最小用法说明。
- 示例数据用假数据：text 用 calc 表达式，别把真实对话粘进去。

## 自测题

1. 模型级示例写在哪？
   <details><summary>看答案</summary>
   model_config 的 json_schema_extra={'examples': [完整对象]}。
   </details>
2. 示例数据参与校验吗？
   <details><summary>看答案</summary>
   不参与，只进文档；但应保证示例本身合法。
   </details>
3. 多个带说明的示例用什么？
   <details><summary>看答案</summary>
   参数的 openapi_examples，可命名并加 summary/description。
   </details>
