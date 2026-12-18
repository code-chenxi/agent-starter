# Cookie 参数模型（清单 阶段1 15-cookie-param-models）

官方链接：https://fastapi.tiangolo.com/tutorial/cookie-param-models/

Cookie 一多同样收进模型：`Annotated[Cookies, Cookie()]`，和查询参数模型（第7节）完全同构，只是来源换成 Cookie。

## 核心要点

- **Cookie 模型 = BaseModel + `Annotated[Model, Cookie()]`**，字段即 Cookie 名，默认值即缺失时的取值。
- **`extra='forbid'` 在 Cookie 模型上要慎用**：浏览器会带一堆无关 Cookie（统计、广告），forbid 会把正常请求全 422。
- **字段约束照常可用**：Field(pattern=...) 校验会话 id 格式等。
- **模型复用**：多个接口共用同一组 Cookie（会话+主题+语言），定义一次处处注入。
- **与查询模型的区别只有来源**：Query() 换 Cookie()，其余写法、校验、文档生成一致。

## 最小示例

```python
from typing import Annotated
from fastapi import Cookie
from pydantic import BaseModel

class SessionCookies(BaseModel):
    session_id: str | None = None
    theme: str = "light"
    lang: str = "zh"

@app.get("/me")
def me(cookies: Annotated[SessionCookies, Cookie()]):
    return cookies.model_dump()
```

完整可运行示例：`examples/stage1/15_cookie_param_models.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 网页版 Agent 的会话、主题、语言三个 Cookie 收成 SessionCookies 模型，各接口统一注入。
- 切记别对 Cookie 模型开 extra='forbid'，浏览器杂 Cookie 会误伤。
- 模型字段给默认值，匿名访问（无 Cookie）也能正常走默认主题/语言。

## 自测题

1. Cookie 模型怎么注入？
   <details><summary>看答案</summary>
   Annotated[模型类, Cookie()]。
   </details>
2. 为什么 Cookie 模型慎用 extra='forbid'？
   <details><summary>看答案</summary>
   浏览器会带无关 Cookie，forbid 会误杀正常请求。
   </details>
3. 和查询参数模型的区别？
   <details><summary>看答案</summary>
   只有来源标注不同（Cookie() vs Query()），其余同构。
   </details>
