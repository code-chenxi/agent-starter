# Schema 示例数据（清单 阶段1 11-schema-extra-example）

官方链接：https://fastapi.tiangolo.com/tutorial/schema-extra-example/

给模型和参数配示例数据，/docs 里就能一键填充试调，调用方照着改。示例分三层：字段级、模型级、参数级。

## 本节目标

- 能给模型配完整请求体示例
- 知道三层示例的区别与取舍
- 知道示例不校验但必须自洽合法

## 核心要点速览

- **字段级示例**：`Field(examples=['calc 1+1'])`，单个字段的示例值（第9节已见）。
- **模型级示例**：`model_config = ConfigDict(json_schema_extra={'examples': [{...完整对象...}]})`，给整个请求体一个可填充的样例。
- **参数级多示例**：Query/Body 的 `openapi_examples` 可给多个带名字和说明的示例，如「正常请求」「带温度」两套。
- **示例只进文档不参与校验**：示例写错类型也不会让接口报错，但会误导调用方，要保证示例本身合法。
- **示例即活文档**：给 /agent 配一个 calc 示例，别人打开 /docs 点 Try it out 就能跑通，比写十行说明强。
- **敏感数据别进示例**：示例会出现在公开的 openapi.json 里，不要放真密钥、真用户数据。

## 三层示例的位置

字段级 examples 解决「这个字段长什么样」；模型级 examples 解决「整个请求体长什么样」；参数级 openapi_examples 解决「几种典型调用场景」。

日常够用组合：模型级给一个完整示例 + 关键字段给 examples，不必三层全配。

响应模型同样可配示例，让调用方预知返回结构（配合第17节）。

## openapi_examples 的写法

结构是字典：键是示例名，值含 summary、description、value 三件套，/docs 里可下拉切换。

适合同一接口多种合法形态：如 /agent 的「计算类输入」「闲聊类输入」各一个示例。

它挂在 Body()/Query() 参数上：`Annotated[AgentRequest, Body(openapi_examples={...})]`。

```python
Body(openapi_examples={'calc': {'summary': '计算', 'value': {'text': 'calc 1+1'}}})
```

## 示例的维护意识

字段改名/加必填后同步改示例，否则文档示例一试就 422，反而砸招牌。

示例值要贴近真实业务（calc 表达式）而不是 'string' 占位符，占位符等于没示例。

openapi.json 是公开的，示例里永远用假数据。

## 完整示例

运行 `examples/stage1/11_schema_extra_example.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from pydantic import BaseModel, ConfigDict, Field

class AgentRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"text": "calc 12*8+5", "temperature": 0.7}]})
    text: str = Field(min_length=1, max_length=500)
    temperature: float = Field(0.7, ge=0, le=2)
```

## 常见坑

- 示例与模型脱节，一试就 422。
- 示例里放真实密钥/用户数据。
- 只写 'string' 占位符，等于没配。
- 三层示例全配导致维护负担，抓重点即可。

## 项目对照（agent-starter）

- 给 AgentRequest 配 calc 示例后，/docs 试调零门槛，演示项目时直接点。
- 以后工具参数模型各配一个示例，等于给每个工具写了最小用法说明。
- 示例数据用假数据：text 用 calc 表达式，别把真实对话粘进去。

## 本章自检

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

- [ ] 能给模型配完整请求体示例
- [ ] 知道三层示例的区别与取舍
- [ ] 知道示例不校验但必须自洽合法
