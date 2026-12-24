# 简单 OAuth2：把登录校验补真

清单：[阶段1 37-security-simple-oauth2](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/security/simple-oauth2/

## 本节目标

- 会写完整的登录校验：查用户、比哈希、发 token
- 知道错误提示为什么不区分用户名错还是密码错
- 能说清本节 token 可伪造的缺陷

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **登录三步**：按用户名查库 → 校验密码哈希 → 都对才发 token。任何一步失败都返回同样的错误，不泄露是哪一步错。
- **密码只存哈希**：库里存 `hashed_password`，永远不存明文。即使数据库泄露，攻击者拿到的也不是能直接登录的密码。
- **本节哈希是假的**：`fake_hash_password` 只是加前缀，毫无安全性，纯粹演示「存哈希、比哈希」的形状。真项目用 bcrypt/argon2 类算法（38 节）。
- **登录失败用 400**：官方示例对用户名或密码错误返回 400 + `Incorrect username or password`，文案不区分两者，防枚举。
- **token 仍是用户名**：发出去的 token 还是用户名本身，所以知道用户名就能绕过登录直接伪造——这是本节故意留的洞，38 节用 JWT 签名堵上。
- **完整链路跑通**：登录拿 token → 带头访问 `/users/me` → 依赖链查用户查状态。至此认证的骨架和血肉齐了，只差 token 防伪。
- **scope 先不碰**：OAuth2 的权限范围（scope）在进阶阶段讲，本节先把身份认证做对，授权是另一层。

</details>

## 最小示例

```python
def fake_hash_password(password: str) -> str:
    return "fakehashed" + password  # 仅演示，毫无安全性

@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    record = fake_users_db.get(form.username)
    if not record or fake_hash_password(form.password) != record["hashed_password"]:
        raise HTTPException(400, "用户名或密码不正确")
    return {"access_token": form.username, "token_type": "bearer"}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/token&quot;)<br>
async def login(form_data: Annotated[<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;OAuth2PasswordRequestForm, Depends()]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;user_dict = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">fake_users_db.get(form_data.username)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;if not user_dict:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise HTTPException(status_code=400,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detail=&quot;Incorrect username or password&quot;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;user = UserInDB(**user_dict)<br>
&nbsp;&nbsp;&nbsp;&nbsp;hashed = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">fake_hash_password(form_data.password)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;if not hashed == user.hashed_password:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise HTTPException(status_code=400,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detail=&quot;Incorrect username or password&quot;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">&quot;access_token&quot;: user.username</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;token_type&quot;: &quot;bearer&quot;}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">查用户</b>：登录先按用户名查库，查不到和密码错回同一句提示，不泄露哪错</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">比哈希</b>：官方演示用假哈希，真项目用 argon2/bcrypt 慢哈希加盐</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">token 仍可伪造</b>：本节已知缺陷：token 还是用户名，下一节 JWT 解决</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. 为什么库里只存密码哈希不存明文？
   <details><summary>看答案</summary>
   数据库泄露时攻击者拿不到可直接登录的明文密码。
   </details>
2. 登录失败为什么不区分用户名错还是密码错？
   <details><summary>看答案</summary>
   防止攻击者枚举哪些用户名存在。
   </details>
3. 本节方案最大的洞是什么？
   <details><summary>看答案</summary>
   token 就是用户名，知道用户名即可伪造，绕过登录。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**把登录校验补真：查用户、比哈希、发 token**。错误提示不区分用户名/密码错，token 可伪造是本节已知缺陷。
