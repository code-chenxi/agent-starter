# Cookie 参数（清单 阶段1 13-cookie-params）

官方链接：https://fastapi.tiangolo.com/tutorial/cookie-params/

读请求 Cookie 和读查询参数一样简单：`Annotated[str | None, Cookie()] = None`。区别只在数据来源是 Cookie 头而非 URL。

## 本节目标

- 能用 Cookie() 读可选 Cookie
- 知道 Cookie 不可信需服务端查证
- 知道写 Cookie 在进阶主题

## 核心要点速览

- **`Cookie()` 标注参数来源是 Cookie**：`session_id: Annotated[str | None, Cookie()] = None`，不写 Cookie() 会被当查询参数。
- **Cookie 参数通常设可选**：浏览器可能没带，默认 None 后在函数里判断，没登录就走匿名或 401。
- **必填 Cookie 缺失返回 422**，但认证场景更推荐自己判断后抛 401，语义更准。
- **校验规则同构**：Cookie(min_length=...)、pattern 等与 Query 一致，Annotated 模式不变。
- **写 Cookie 不在这一节**：响应里 Set-Cookie 用 Response.set_cookie（进阶第7节），本节只读。
- **Cookie 适合会话标识、偏好设置**；API 令牌更常见放 Authorization 头（安全章节），别混用。

## 读取与可选处理

浏览器把 Cookie 放在 Cookie 头里以 name=value; name2=value2 形式发送，FastAPI 解析后按参数名匹配。

参数名与 Cookie 名不一致时用 Cookie(alias='session-id') 映射，和 Query alias 同理。

多个 Cookie 参数逐个声明即可；成组时用 Cookie 模型（第15节）。

## 校验与安全注意

Cookie 值来自客户端，可被篡改：会话 id 要在服务端查证，不能因为带了就信任其内容。

敏感 Cookie 应设 HttpOnly（防 JS 读取）、Secure（仅 HTTPS）、SameSite（防 CSRF），这些在 set_cookie 时配置。

校验 pattern 只能挡格式，挡不住伪造，认证逻辑必须服务端验证。

```python
session_id: Annotated[str | None, Cookie()] = None
# 拿到后去服务端会话表查证, 不能直接信任
```

## 与 Header 的关系

Cookie 本质是特殊的请求头，FastAPI 单独给 Cookie() 是为了语义清晰和文档正确分类。

读普通头用 Header()（下一节），读 Cookie 用 Cookie()，不要用 Header 硬读 Cookie 头。

## 完整示例

运行 `examples/stage1/13_cookie_params.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Cookie

@app.get("/me")
def me(session_id: Annotated[str | None, Cookie()] = None):
    return {"session_id": session_id, "logged_in": session_id is not None}
```

## 常见坑

- 忘了 Cookie() 参数变查询参数。
- 信任 Cookie 内容不做服务端查证。
- 必填 Cookie 缺失给 422 而非 401，语义错位。
- 把 API 令牌塞 Cookie 又不设 HttpOnly/SameSite。

## 项目对照（agent-starter）

- Agent 若做网页版登录态，会话 id 放 Cookie 里随请求自动带上，接口用 Cookie() 读。
- 用户偏好如主题、默认模型可存 Cookie，接口读出来决定默认行为。
- 纯 API 调用（curl/程序）不带 Cookie，所以 /agent 本身别依赖 Cookie 才能工作。

## 本章自检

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

- [ ] 能用 Cookie() 读可选 Cookie
- [ ] 知道 Cookie 不可信需服务端查证
- [ ] 知道写 Cookie 在进阶主题
