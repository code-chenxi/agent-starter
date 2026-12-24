# Cookie 参数

清单：[阶段1 13-cookie-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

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

## 1. 读取与可选处理

浏览器把 Cookie 放在 Cookie 头里以 name=value; name2=value2 形式发送，FastAPI 解析后按参数名匹配。

参数名与 Cookie 名不一致时用 Cookie(alias='session-id') 映射，和 Query alias 同理。

多个 Cookie 参数逐个声明即可；成组时用 Cookie 模型（第15节）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/me&quot;)<br>
def me(session_id: Annotated[str | None, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Cookie()</span>] = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;session_id&quot;: session_id,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;logged_in&quot;: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">session_id is not None</span>}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Cookie()</b>：声明从 Cookie 头取数，约等于 Spring 的 @CookieValue</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">可选 Cookie</b>：没带 Cookie 不报错，拿到 None 自己判断登录态</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">别直接信任</b>：Cookie 可伪造，拿到后要去服务端会话表查证</span></div>
</div>
</div>

**问**：不写 Cookie() 会怎样？

<details><summary>看答案</summary>
参数被当查询参数，从 URL 取值，Cookie 里传了也不生效。
</details>

## 2. 校验与安全注意

Cookie 值来自客户端，可被篡改：会话 id 要在服务端查证，不能因为带了就信任其内容。

敏感 Cookie 应设 HttpOnly（防 JS 读取）、Secure（仅 HTTPS）、SameSite（防 CSRF），这些在 set_cookie 时配置。

校验 pattern 只能挡格式，挡不住伪造，认证逻辑必须服务端验证。

```python
session_id: Annotated[str | None, Cookie()] = None
# 拿到后去服务端会话表查证, 不能直接信任
```

**问**：Cookie 参数为什么通常可选？

<details><summary>看答案</summary>
客户端可能没带；设默认 None 后业务层决定匿名还是 401。
</details>

## 3. 与 Header 的关系

Cookie 本质是特殊的请求头，FastAPI 单独给 Cookie() 是为了语义清晰和文档正确分类。

读普通头用 Header()（下一节），读 Cookie 用 Cookie()，不要用 Header 硬读 Cookie 头。

**问**：怎么写 Cookie 给浏览器？

<details><summary>看答案</summary>
响应对象 set_cookie，进阶主题；本节只读。
</details>

## 4. 完整示例

运行 `examples/stage1/13_cookie_params.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Cookie

@app.get("/me")
def me(session_id: Annotated[str | None, Cookie()] = None):
    return {"session_id": session_id, "logged_in": session_id is not None}
```

## 5. 常见坑

- 忘了 Cookie() 参数变查询参数。
- 信任 Cookie 内容不做服务端查证。
- 必填 Cookie 缺失给 422 而非 401，语义错位。
- 把 API 令牌塞 Cookie 又不设 HttpOnly/SameSite。

## 6. 项目对照（agent-starter）

- Agent 若做网页版登录态，会话 id 放 Cookie 里随请求自动带上，接口用 Cookie() 读。
- 用户偏好如主题、默认模型可存 Cookie，接口读出来决定默认行为。
- 纯 API 调用（curl/程序）不带 Cookie，所以 /agent 本身别依赖 Cookie 才能工作。

## 总结

一句话：**Cookie 参数用 Annotated[..., Cookie()] 声明**。可选写法避免没带就 422，值本身不可信、必须服务端查证。

## 本章自检

- [ ] 能用 Cookie() 读可选 Cookie
- [ ] 知道 Cookie 不可信需服务端查证
- [ ] 知道写 Cookie 在进阶主题
