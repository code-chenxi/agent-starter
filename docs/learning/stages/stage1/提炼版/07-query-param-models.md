# 查询参数模型（清单 阶段1 07-query-param-models）

官方链接：https://fastapi.tiangolo.com/tutorial/query-param-models/

查询参数一多（分页+过滤+排序七八个），逐个写在函数签名里又长又难复用。把它们收进一个 BaseModel，用 `Annotated[Model, Query()]` 一次注入。

## 核心要点

- **查询参数模型 = 普通 BaseModel + `Annotated[FilterParams, Query()]`**，字段即查询参数，默认值/校验规则写在模型里。
- **模型里可用 Field 加约束**：`limit: int = Field(10, ge=1, le=100)`，和请求体字段同一套写法。
- **`model_config = ConfigDict(extra='forbid')`** 让未知查询参数直接 422，拼错参数名不再被静默忽略。
- **模型可跨接口复用**：多个列表接口共用同一套分页过滤参数，改一处全生效。
- **函数里拿到的是模型对象**：`params.limit`、`params.offset` 属性访问，有补全。
- **与逐个参数的取舍**：参数 ≤3 个逐个写更直白；成组出现、要复用、要 forbid 未知参数时用模型。
- **字段名即参数名**，要别名（如 order-by）用 Field(alias=...) 并配 populate_by_name。

## 最小示例

```python
from typing import Annotated
from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

class PageParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
    keyword: str | None = None

@app.get("/calls")
def list_calls(params: Annotated[PageParams, Query()]):
    return params.model_dump()
```

完整可运行示例：`examples/stage1/07_query_param_models.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- Agent 调用历史、会话列表、工具列表将来都用同一套分页参数，抽 PageParams 模型复用正合适。
- extra='forbid' 能抓出调用方把 limit 拼成 limt 的错误，而不是默默返回默认 10 条让人困惑。
- 排序字段 order_by 若限定取值，可在模型里用 Literal['time','tool'] 约束。

## 自测题

1. 查询参数模型怎么注入函数？
   <details><summary>看答案</summary>
   参数标注 Annotated[模型类, Query()]。
   </details>
2. extra='forbid' 解决什么问题？
   <details><summary>看答案</summary>
   未知/拼错的查询参数直接 422，而不是被忽略用默认值。
   </details>
3. 什么时候不值得用模型？
   <details><summary>看答案</summary>
   参数很少且不复用时，逐个写更直白。
   </details>
