# 额外响应定义

清单：[阶段2 06-additional-responses](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/additional-responses/（MIT 许可）

## 本节目标

- 能给接口声明 404/429 错误模型
- 知道声明与运行时是两件事
- 全站统一错误模型

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **responses 按状态码声明**：每个码可给 model、description、content 示例
- **只管文档不管运行时**：声明了 404 模型，代码里仍要 raise HTTPException 真正返回
- **统一错误模型**：全站共用一个 Message/Error 模型，前端只写一套解析
- **可与 response_model 并存**：成功走 response_model，失败走 responses 里的模型
- **别声明不存在的码**：文档写了 403 代码从不返回，契约就成了谎言

</details>

## 最小示例

```python
class Message(BaseModel):
    detail: str

@app.get('/items/{id}', responses={404: {'model': Message}})
def get_item(id: int): ...
```

完整可运行示例：`examples/stage2/06_additional_responses.py`

## 项目对照（agent-starter）

对照 agent-starter：/chat 声明 429（限流）与 502（上游模型故障）的错误模型，前端联调时不用等真出错才知道格式。

## 一问一答（自测题）

**问**：responses 参数改变运行时行为吗？

<details><summary>看答案</summary>
不，只进 OpenAPI 文档。
</details>

**问**：真正返回 404 靠什么？

<details><summary>看答案</summary>
raise HTTPException(404, ...)。
</details>

**问**：为什么统一错误模型？

<details><summary>看答案</summary>
前端一套解析走天下。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

responses={404: {...}} 把错误响应的模型写进 OpenAPI，文档里不再只有成功一种结局，客户端能提前写好分支。

- 只声明不抛，运行时返回默认格式与文档不符
- 每个接口自创错误格式，前端写 N 套解析
