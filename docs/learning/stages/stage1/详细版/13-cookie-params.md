# Cookie 参数

清单：[阶段1 13-cookie-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/cookie-params/

## 本节目标

- 能用 Cookie() 读可选 Cookie
- 知道 Cookie 不可信需服务端查证
- 知道写 Cookie 在进阶主题

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **`Cookie()` 标注参数来源是 Cookie**：`session_id: Annotated[str | None, Cookie()] = None`，不写 Cookie() 会被当查询参数。
- **Cookie 参数通常设可选**：浏览器可能没带，默认 None 后在函数里判断，没登录就走匿名或 401。
- **必填 Cookie 缺失返回 422**，但认证场景更推荐自己判断后抛 401，语义更准。
- **校验规则同构**：Cookie(min_length=...)、pattern 等与 Query 一致，Annotated 模式不变。
- **写 Cookie 不在这一节**：响应里 Set-Cookie 用 Response.set_cookie（进阶第7节），本节只读。
- **Cookie 适合会话标识、偏好设置**；API 令牌更常见放 Authorization 头（安全章节），别混用。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

定义 `Cookie` 参数与定义 `Query` 和 `Path` 参数一样。

### 导入 `Cookie` { #import-cookie }

首先，导入 `Cookie`：

```python
from typing import Annotated

from fastapi import Cookie, FastAPI

app = FastAPI()

@app.get("/items/")
async def read_items(ads_id: Annotated[str | None, Cookie()] = None):
    return {"ads_id": ads_id}
```

### 声明 `Cookie` 参数 { #declare-cookie-parameters }

声明 `Cookie` 参数的方式与声明 `Query` 和 `Path` 参数相同。

你可以定义默认值，以及所有额外的验证或注解参数：

```python
from typing import Annotated

from fastapi import Cookie, FastAPI

app = FastAPI()

@app.get("/items/")
async def read_items(ads_id: Annotated[str | None, Cookie()] = None):
    return {"ads_id": ads_id}
```

> **注意：技术细节**
>
>
> `Cookie` 、`Path` 、`Query` 是**兄弟类**，都继承自共用的 `Param` 类。
>
> 注意，从 `fastapi` 导入的 `Query`、`Path`、`Cookie` 等对象，实际上是返回特殊类的函数。
>

> **注意：注意**
>
>
> 必须使用 `Cookie` 声明 cookie 参数，否则该参数会被解释为查询参数。
>

> **注意：注意**
>
>
> 请注意，由于**浏览器会以特殊方式并在幕后处理 cookies**，它们**不会**轻易允许**JavaScript**访问它们。
>
> 如果你前往位于 `/docs` 的**API 文档界面**，你可以看到你的*路径操作*中有关 cookies 的**文档**。
>
> 但即使你**填写了数据**并点击 "Execute"，由于文档界面依赖于**JavaScript**工作，cookies 也不会被发送，你会看到一个**错误**消息，好像你没有填写任何值一样。
>

### 小结 { #recap }

使用 `Cookie` 声明 cookie 参数的方式与 `Query` 和 `Path` 相同。

## 增补：标注图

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

## 增补：一问一答

**问**：不写 Cookie() 会怎样？

<details><summary>看答案</summary>
参数被当查询参数，从 URL 取值，Cookie 里传了也不生效。
</details>

**问**：Cookie 参数为什么通常可选？

<details><summary>看答案</summary>
客户端可能没带；设默认 None 后业务层决定匿名还是 401。
</details>

**问**：怎么写 Cookie 给浏览器？

<details><summary>看答案</summary>
响应对象 set_cookie，进阶主题；本节只读。
</details>

## 增补：项目对照（agent-starter）

- Agent 若做网页版登录态，会话 id 放 Cookie 里随请求自动带上，接口用 Cookie() 读。
- 用户偏好如主题、默认模型可存 Cookie，接口读出来决定默认行为。
- 纯 API 调用（curl/程序）不带 Cookie，所以 /agent 本身别依赖 Cookie 才能工作。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**Cookie 参数用 Annotated[..., Cookie()] 声明**。可选写法避免没带就 422，值本身不可信、必须服务端查证。

## 本章自检

- [ ] 能用 Cookie() 读可选 Cookie
- [ ] 知道 Cookie 不可信需服务端查证
- [ ] 知道写 Cookie 在进阶主题
