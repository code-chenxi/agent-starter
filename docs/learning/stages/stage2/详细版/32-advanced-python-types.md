# 高级 Python 类型（清单 阶段2 32-advanced-python-types）

官方：https://fastapi.tiangolo.com/advanced/advanced-python-types/
示例：`examples/stage2/32_advanced_python_types.py`

## 1. 为什么类型要写准
FastAPI 的核心卖点就是类型即契约：校验、文档、编辑器提示、生成客户端都从类型派生。`str` 只能表达「是字符串」，表达不了「只能是 asc/desc」「tool=calc 时必须有 expr」。高级类型把这些业务约束写进类型系统，非法输入在校验层统一 422，接口函数里拿到的一定是合法形态，不用再写一堆防御性判断。

## 2. Literal：枚举型取值
```python
from typing import Literal
from fastapi import Query

@app.get("/items")
def items(sort: Literal["asc", "desc"] = Query("asc")):
    return {"sort": sort}
```
传 sort=random 直接 422，/docs 里显示可选值。适合排序方向、模式开关、状态枚举。值多且要复用时可配合 Enum 类；Literal 胜在轻量、直接写在签名里。对照 Java：相当于枚举参数，只是 Python 不需要单独定义枚举类。

## 3. 判别联合：多形态请求体
Agent 工具调用是典型多形态：每种工具参数不同，靠 tool 字段区分。
```python
from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field

class CalcCall(BaseModel):
    tool: Literal["calc"] = "calc"
    expr: str

class SearchCall(BaseModel):
    tool: Literal["search"] = "search"
    query: str

ToolCall = Annotated[Union[CalcCall, SearchCall], Field(discriminator="tool")]

@app.post("/dispatch")
def dispatch(call: ToolCall):
    return {"routed_to": call.tool, "type": type(call).__name__}
```
校验时先看 tool 值直达对应模型，不用逐个试错，错误信息也只报相关分支。接口里可用 isinstance 或 match 分发，编辑器知道每个分支有哪些字段。示例验证了 calc/search 正确分发、未知工具 422。

## 4. TypedDict：有结构的字典
```python
from typing import TypedDict

class Usage(TypedDict):
    prompt_tokens: int
    completion_tokens: int
```
适合上游返回的固定键字典（如模型 usage）、内部传递的结构化数据。比裸 dict 多了键与类型约束，比 BaseModel 少了校验开销与方法。注意 TypedDict 运行时仍是普通 dict，校验靠 Pydantic 在边界处做；内部代码用它主要图编辑器提示与静态检查。

## 5. 其他常用高级类型
- **Annotated + 约束**：`Annotated[str, Field(min_length=1)]`，约束与类型同行。
- **Union / X | None**：多形态或可空，阶段0 已学。
- **泛型模型**：分页响应 `Page[T]` 这类复用结构。
- **NewType / 类型别名**：给 str 起业务名（如 TaskId），防参数传反。
用多少取决于约束复杂度：能用 Literal 表达的别写手动 if，能用判别联合的别用裸 dict 兜底。

## 6. 联系本项目
当前 ToolCall 是 `tool: str | None` + `args: dict`，校验全靠手写：未知工具手动 422、参数缺失靠工具函数报错。改判别联合后：
1. 每种工具一个模型，参数字段明确。
2. 模型输出先过判别联合校验，非法直接 422，错误信息指明分支。
3. 分发用 match，新增工具加一个模型+一个分支，漏处理编辑器/类型检查能提醒。
这是第 2 周工具调用正规化的关键一步，示例就是缩小版。

## 7. 与 OpenAPI/生成/AI 的联动
类型写准的收益会外溢：/docs 显示枚举与分支结构，生成客户端（31 节）产出精确类型，AI 读 schema（38 节）生成的调用代码更准。反之裸 dict 会把不确定性传给所有下游。写类型时多花一分钟，下游省一小时。

## 8. 边界与代价
类型不是越复杂越好：过度嵌套的联合会让错误信息难读、生成客户端臃肿。判别字段设计要稳定，改 Literal 值是破坏性契约变更。动态性真很强的数据（如任意 JSON 配置）保留 dict 并在文档注明，不要硬套模型。

## 9. match 分发形态
判别联合拿到手后用 match 按类型分发，分支清晰且类型检查能查漏：
```python
def handle(call: ToolCall):
    match call:
        case CalcCall(expr=expr):
            return calc(expr)
        case SearchCall(query=query):
            return search(query)
```
新增工具类型后若忘了加分支，静态检查（mypy/Pylance）会提示未穷尽——这是裸 dict 方案给不了的安全网。运行时再加兜底 else 抛错，双保险。

## 10. 与模型输出校验的配合
大模型输出的工具调用先过判别联合校验再执行：结构非法直接拒绝并把错误反馈给模型重试或返回 422，绝不把未校验的 dict 透传给工具函数。校验层就是 Agent 的安全边界之一，和阶段1 学的响应模型是同一思想：不信任外部输入，包括模型输出。

## 常见坑
- 判别字段各分支 Literal 值重复，判别失效或报错。
- 用 str + 手动校验代替 Literal，文档与校验脱节。
- TypedDict 以为运行时会校验键缺失——边界处要靠 Pydantic。
- 改 Literal 值不通知调用方，契约悄悄破坏。

## 本章自检
- [ ] 能用 Literal 限定查询参数并验证 422
- [ ] 能把工具调用改成判别联合并分发
- [ ] 能区分 TypedDict 与 BaseModel 的适用场景
