# 请求体（清单 阶段1 04-body） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/body/

POST/PUT 传结构化 JSON 数据时，把数据形状声明成 Pydantic `BaseModel`，函数参数标这个模型，FastAPI 自动解析+校验+转成对象。

## 核心要点

- **请求体 = BaseModel 子类**：字段即 JSON 的键，类型注解即校验规则；参数标模型类型就自动从请求体取数。
- **字段无默认值 = 必填，缺失或类型不对返回 422**，detail 精确到字段名，函数不执行。
- **字段有默认值 = 可选**：`description: str | None = None` 不传就是 None。
- **拿到的是模型对象不是 dict**：用 `req.text` 属性访问；要转回 dict 用 `req.model_dump()`，排除未传字段用 `model_dump(exclude_unset=True)`。
- **请求体与路径/查询参数可同接口共存**：PUT /sessions/{id}?notify=true + JSON 体，FastAPI 自动分拣。
- **数字字段传字符串数字会被转换**（如 price 传 "9.9" 转 float），这是 Pydantic 的宽松模式；要严格拒绝需另配。
- **和 Spring 对照**：BaseModel ≈ DTO 类，参数标模型 ≈ `@RequestBody`，校验失败 422 ≈ `@Valid` 失败的 400（状态码不同）。

## 最小示例

```python
from pydantic import BaseModel

class AgentRequest(BaseModel):
    text: str
    temperature: float = 0.7

@app.post("/agent")
def agent(req: AgentRequest):
    return {"text": req.text, "temperature": req.temperature}
```

完整可运行示例：`examples/stage1/04_body.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- app.py 的 AgentRequest 就是这一节的标准用法：text 必填、Field 限长、validator 去空白。
- ToolCall 模型校验 mock_llm 的输出，说明 BaseModel 不只校验 HTTP 请求，任何 dict 都能 model_validate。
- 以后加 temperature、max_tokens 等生成参数，就往 AgentRequest 加带默认值的字段，老调用方不受影响。

## 自测题

1. 请求体缺必填字段返回什么？
   <details><summary>看答案</summary>
   422，detail 指出缺哪个字段，函数不执行。
   </details>
2. 模型对象怎么转 dict 且只含调用方传过的字段？
   <details><summary>看答案</summary>
   req.model_dump(exclude_unset=True)。
   </details>
3. price: float 传 "9.9" 字符串会怎样？
   <details><summary>看答案</summary>
   被 Pydantic 转换为 9.9 通过校验（宽松模式）。
   </details>
