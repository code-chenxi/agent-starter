# Cookie 参数（清单 阶段1 13-cookie-params）

官方链接：https://fastapi.tiangolo.com/tutorial/cookie-params/

读请求 Cookie 和读查询参数一样简单：`Annotated[str | None, Cookie()] = None`。区别只在数据来源是 Cookie 头而非 URL。

## 核心要点

- **`Cookie()` 标注参数来源是 Cookie**：`session_id: Annotated[str | None, Cookie()] = None`，不写 Cookie() 会被当查询参数。
- **Cookie 参数通常设可选**：浏览器可能没带，默认 None 后在函数里判断，没登录就走匿名或 401。
- **必填 Cookie 缺失返回 422**，但认证场景更推荐自己判断后抛 401，语义更准。
- **校验规则同构**：Cookie(min_length=...)、pattern 等与 Query 一致，Annotated 模式不变。
- **写 Cookie 不在这一节**：响应里 Set-Cookie 用 Response.set_cookie（进阶第7节），本节只读。
- **Cookie 适合会话标识、偏好设置**；API 令牌更常见放 Authorization 头（安全章节），别混用。

## 最小示例

```python
from typing import Annotated
from fastapi import Cookie

@app.get("/me")
def me(session_id: Annotated[str | None, Cookie()] = None):
    return {"session_id": session_id, "logged_in": session_id is not None}
```

完整可运行示例：`examples/stage1/13_cookie_params.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- Agent 若做网页版登录态，会话 id 放 Cookie 里随请求自动带上，接口用 Cookie() 读。
- 用户偏好如主题、默认模型可存 Cookie，接口读出来决定默认行为。
- 纯 API 调用（curl/程序）不带 Cookie，所以 /agent 本身别依赖 Cookie 才能工作。

## 自测题

1. 不写 Cookie() 会怎样？
   <details><summary>看答案</summary>
   参数被当查询参数，从 URL 取值，Cookie 里传了也不生效。
   </details>
2. Cookie 参数为什么通常可选？
   <details><summary>看答案</summary>
   客户端可能没带；设默认 None 后业务层决定匿名还是 401。
   </details>
3. 怎么写 Cookie 给浏览器？
   <details><summary>看答案</summary>
   响应对象 set_cookie，进阶主题；本节只读。
   </details>
