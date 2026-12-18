# 请求头参数模型（清单 阶段1 16-header-param-models）

官方链接：https://fastapi.tiangolo.com/tutorial/header-param-models/

请求头成组出现时收进模型：`Annotated[Headers, Header()]`。与 Cookie 模型同构，注意头名下划线转换在模型字段上同样生效。

## 核心要点

- **Header 模型 = BaseModel + `Annotated[Model, Header()]`**，字段即头名（下划线转连字符）。
- **同样慎用 extra='forbid'**：浏览器/代理会带大量标准头，forbid 必误杀。
- **字段默认值处理缺失头**：追踪 ID 可选、User-Agent 可选，都给 None 默认。
- **约束照常**：Field(min_length=...) 校验 API Key 格式等。
- **复用价值**：追踪+鉴权+客户端信息一组头，多个接口共用同一模型，日志字段统一。

## 最小示例

```python
from typing import Annotated
from fastapi import Header
from pydantic import BaseModel

class TraceHeaders(BaseModel):
    x_request_id: str | None = None
    user_agent: str | None = None
    x_client_version: str | None = None

@app.get("/ping")
def ping(headers: Annotated[TraceHeaders, Header()]):
    return headers.model_dump()
```

完整可运行示例：`examples/stage1/16_header_param_models.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 给所有接口统一注入 TraceHeaders，日志里固定带 request_id 和客户端版本，排查问题有据可查。
- X-API-Key 若做简单鉴权可放进头模型并校验格式，正式鉴权走安全章节依赖。
- 头模型字段全可选，保证 curl 裸调不带头也能通。

## 自测题

1. Header 模型字段 x_request_id 匹配哪个头？
   <details><summary>看答案</summary>
   X-Request-Id，转换规则与单参数一致。
   </details>
2. 为什么不能 extra='forbid'？
   <details><summary>看答案</summary>
   请求会带大量标准头，forbid 会误杀。
   </details>
3. 与 Cookie 模型的区别？
   <details><summary>看答案</summary>
   来源标注 Header() vs Cookie()，其余同构。
   </details>
