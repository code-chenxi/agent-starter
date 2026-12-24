# 安全第一步：OAuth2 密码模式的骨架

清单：[阶段1 35-security-first-steps](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/security/first-steps/

## 本节目标

- 能说清发 token 的接口和验 token 的接口分工
- 会用 OAuth2PasswordBearer + OAuth2PasswordRequestForm 搭登录骨架
- 知道本节假 token 为什么不能上线

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **OAuth2PasswordBearer 声明 token 从哪来**：`OAuth2PasswordBearer(tokenUrl="token")` 告诉 FastAPI 和文档页：登录接口在 `/token`，token 放在 `Authorization: Bearer <token>` 头里。
- **它本身是一个依赖**：把 `token: Annotated[str, Depends(oauth2_scheme)]` 写进路由参数，FastAPI 自动从请求头抽 token；没带头直接 401，路由函数根本不执行。
- **登录接口收的是表单不是 JSON**：`/token` 用 `OAuth2PasswordRequestForm`，字段固定叫 `username`、`password`，按 `application/x-www-form-urlencoded` 提交，这是 OAuth2 规范定的，别改名。
- **返回格式也是规范定的**：登录成功返回 `{"access_token": ..., "token_type": "bearer"}`，字段名不能自创，前端和文档页的 Authorize 按钮都按这个格式解析。
- **本节 token 是假的**：示例里直接把用户名当 token 发回去，纯粹演示流程；任何人猜到用户名就能冒充，绝不能这样上线。
- **文档页能直接试**：打开 `/docs` 点 Authorize，填用户名密码，Swagger UI 会自动调 `/token` 并给后续请求带上头——这正是 `tokenUrl` 声明的作用。
- **401 与 WWW-Authenticate**：没带或带错 token 时返回 401，并带 `WWW-Authenticate: Bearer` 头告诉客户端该用什么方式认证。

</details>

## 最小示例

```python
from typing import Annotated
from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    return {"access_token": form.username, "token_type": "bearer"}  # 假 token，仅演示

@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
oauth2_scheme = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">OAuth2PasswordBearer(tokenUrl=&quot;token&quot;)</span><br>
<br>
@app.post(&quot;/token&quot;)<br>
async def login(form_data: Annotated[<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">OAuth2PasswordRequestForm</span>, Depends()]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">&quot;access_token&quot;: form_data.username</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;token_type&quot;: &quot;bearer&quot;}<br>
<br>
@app.get(&quot;/items/&quot;)<br>
async def read_items(token: Annotated[str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">Depends(oauth2_scheme)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;token&quot;: token}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">tokenUrl</b>：官方：告诉文档页登录接口在哪，Authorize 按钮靠它</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">登录表单</b>：字段固定 username/password，表单编码不是 JSON，规范定的</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">假 token</b>：本节演示形状，用户名当 token 绝不能上线</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">抽 token</b>：业务接口从 Authorization: Bearer 头抽 token，没带直接 401</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. `/token` 为什么收表单而不是 JSON？
   <details><summary>看答案</summary>
   OAuth2 密码模式规范规定用表单编码，字段名固定 username/password。
   </details>
2. 请求没带 Authorization 头会发生什么？
   <details><summary>看答案</summary>
   依赖直接返回 401，路由函数不执行。
   </details>
3. 本节把用户名当 token 有什么问题？
   <details><summary>看答案</summary>
   token 可猜测、可伪造，等于没有认证，只能演示流程。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**先搭 OAuth2 密码模式的形状：/token 发 token、业务接口带 Bearer token**。本节 token 是假的，后面逐步补真。
