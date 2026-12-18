# 高级 Python 类型（清单 阶段2 32-advanced-python-types）

官方：https://fastapi.tiangolo.com/advanced/advanced-python-types/
示例：`examples/stage2/32_advanced_python_types.py`

## 一句话
**Literal、判别联合、TypedDict 这类高级类型能直接进接口定义，校验、文档、编辑器提示一次到位。**

## 要点
- **Literal**：把取值限定为枚举集合，如 `sort: Literal["asc","desc"]`，非法值自动 422，文档里显示可选值。
- **判别联合（discriminated union）**：多个模型靠一个 Literal 字段区分（如 tool=calc/search），`Field(discriminator="tool")` 让校验直达对应分支，错误信息也精准。
- **TypedDict**：给字典定结构，适合 usage 这类固定键的嵌套数据；比裸 dict 有类型、比 BaseModel 轻。
- Annotated 把校验约束与类型绑一起（阶段1 已用），是高级类型进接口的通用通道。
- 类型写得越准，OpenAPI 文档、生成客户端（31 节）、AI 辅助开发（38 节）质量越高。

## 和本项目对照
本项目 ToolCall 现在是 `tool: str | None` + 裸 dict args，工具名写错、参数缺失都要运行时手动查。改成判别联合后：每种工具一个模型（CalcCall/SearchCall），非法工具名/参数在校验层就 422，接口里拿到的是类型确定的对象。这正是 Agent 工具调用该有的形态，示例已演示分发。

## 最小骨架
```python
class CalcCall(BaseModel):
    tool: Literal["calc"] = "calc"
    expr: str

ToolCall = Annotated[Union[CalcCall, SearchCall], Field(discriminator="tool")]
```

## 易错提醒
- 判别字段各分支必须是不同的 Literal 值，否则判别失效。
- Literal 值改动是契约变更，调用方要同步。

## 自测
1. Literal 相比 str+手动校验好在哪？
2. 判别联合靠什么选分支？
3. TypedDict 与 BaseModel 怎么选？

<details><summary>答案</summary>

1. 校验、文档、编辑器提示自动生成，非法值统一 422。
2. 判别字段的 Literal 值，如 tool 字段。
3. 固定键字典用 TypedDict 轻量；需要校验逻辑/默认值用 BaseModel。

</details>
