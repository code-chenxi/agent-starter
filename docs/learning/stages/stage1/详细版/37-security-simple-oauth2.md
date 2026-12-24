# 简单 OAuth2：把登录校验补真

清单：[阶段1 37-security-simple-oauth2](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/security-simple-oauth2/

前两节的登录接口来者不拒。这一节把 35 的发 token 和 36 的查用户拼起来，并加上**密码校验**：密码不对不发 token。
密码在库里只存哈希，登录时把输入哈希后比对——本节用假哈希演示流程，38 节换真算法。

## 本节目标

- 会写完整的登录校验：查用户、比哈希、发 token
- 知道错误提示为什么不区分用户名错还是密码错
- 能说清本节 token 可伪造的缺陷

## 核心要点速览

- **登录三步**：按用户名查库 → 校验密码哈希 → 都对才发 token。任何一步失败都返回同样的错误，不泄露是哪一步错。
- **密码只存哈希**：库里存 `hashed_password`，永远不存明文。即使数据库泄露，攻击者拿到的也不是能直接登录的密码。
- **本节哈希是假的**：`fake_hash_password` 只是加前缀，毫无安全性，纯粹演示「存哈希、比哈希」的形状。真项目用 bcrypt/argon2 类算法（38 节）。
- **登录失败用 400**：官方示例对用户名或密码错误返回 400 + `Incorrect username or password`，文案不区分两者，防枚举。
- **token 仍是用户名**：发出去的 token 还是用户名本身，所以知道用户名就能绕过登录直接伪造——这是本节故意留的洞，38 节用 JWT 签名堵上。
- **完整链路跑通**：登录拿 token → 带头访问 `/users/me` → 依赖链查用户查状态。至此认证的骨架和血肉齐了，只差 token 防伪。
- **scope 先不碰**：OAuth2 的权限范围（scope）在进阶阶段讲，本节先把身份认证做对，授权是另一层。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

![授权表单](../assets/37-security-simple-oauth2-image04.png)

![登录获取 token](../assets/37-security-simple-oauth2-image05.png)

![带 token 访问 /users/me](../assets/37-security-simple-oauth2-image06.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/security-simple-oauth2/)（MIT 许可）</small>

**问**：登录校验三步是什么？

<details><summary>看答案</summary>
查用户、比密码哈希、成功才发 token。
</details>

## 2. 把前两节拼起来

35 节给了发 token 的接口形状，36 节给了 token 换用户的依赖链。这一节做两件事：登录接口里加真实（形状上的）密码校验；其余原样复用。拼完就是一套能跑的认证，只是 token 还能伪造。学习顺序的用意正在于此：先理解结构，再逐个替换假零件。

**问**：为什么说认证强度取决于 token 防伪？

<details><summary>看答案</summary>
业务接口只认 token，token 可伪造则登录校验形同虚设。
</details>

## 3. 密码校验的正确姿势

```python
record = fake_users_db.get(form.username)
if not record or fake_hash_password(form.password) != record["hashed_password"]:
    raise HTTPException(400, "用户名或密码不正确")
```

要点有三：查不到用户和密码不对走同一个分支、同一个文案；比对的是哈希不是明文；失败不发任何 token。真项目里哈希比对还要用恒定时间比较防时序攻击，成熟库（如 pwdlib、passlib）已处理好，别自己发明。

**问**：真密码哈希应选什么？

<details><summary>看答案</summary>
bcrypt/argon2 等成熟算法与库，不自创。
</details>

## 4. 假哈希为什么危险

`fake_hash_password` 把明文拼在前缀后面，等于明文存储：拿到哈希就等于拿到密码。真哈希算法（bcrypt、argon2）是单向且故意慢的，爆破成本极高。38 节示例用标准库 `hashlib.pbkdf2_hmac` 加盐演示真哈希的形状，生产环境建议直接用官方推荐的密码哈希库。

## 5. token 可伪造：本节的已知缺陷

登录再严格也没用，因为业务接口认的 token 就是用户名，攻击者跳过登录、自己拼 `Authorization: Bearer chenxi` 就进来了。这说明**认证强度取决于 token 的防伪能力**，不取决于登录校验多严。下一节 JWT 用服务端密钥签名，伪造不出有效签名，洞就堵上了。

## 6. 示例验证点

配套示例验证：密码对登录成功并能访问 `/users/me`；密码错 400；用户不存在同样 400 且文案一致；不带 token 访问 401。跑的时候可以试着不登录直接拼 Bearer 头，亲眼确认那个洞存在，学 38 节时就知道签名在防什么。

## 7. 对照前两节：还剩哪些假零件

把 35–37 三节叠起来看，认证链路的完成度一目了然：

| 环节 | 35 节 | 36 节 | 37 节 | 还缺什么 |
|---|---|---|---|---|
| 登录接口形状 | ✅ | — | ✅ | — |
| 密码校验 | ❌ 来者不拒 | — | ✅ 比哈希 | 哈希是假的 |
| token 换用户 | ❌ 只有字符串 | ✅ 依赖链 | ✅ 复用 | — |
| token 防伪 | ❌ | ❌ | ❌ 仍是用户名 | JWT 签名（38 节） |
| 禁用检查 | ❌ | ✅ | 可复用 | — |

这种「先搭结构、再换假零件」的学法有个好处：每节只引入一个新概念，代码增量小。真做项目时顺序可以压缩，但脑子里要清楚每一层在防什么、没防什么，否则容易把演示代码当生产代码。

## 8. 常见坑

- 明文存密码或用可逆「加密」存密码，泄露即全军覆没。
- 登录错误文案区分用户名/密码，帮助攻击者枚举账号。
- 以为登录校验严就安全，忽略 token 本身可伪造。
- 自己发明哈希算法——用成熟库，参数按官方推荐。

## 9. 落到 agent-starter

agent-starter 自用阶段可以先上这套：单用户、密码哈希放环境变量，`/agent` 加认证依赖，防的是公网扫描器乱调接口烧额度。
但只要准备给别人用或绑真实模型 Key，就必须先完成 38 节的 JWT 签名和真哈希，否则 token 伪造等于大门敞开。
自用阶段也要留意：服务若绑了公网可达的地址，扫描器会来试接口，
至少把密码设强、服务只监听内网或走隧道，别把演示配置裸奔在公网上。

## 总结

一句话：**把登录校验补真：查用户、比哈希、发 token**。错误提示不区分用户名/密码错，token 可伪造是本节已知缺陷。

## 本章自检

- [ ] 会写完整的登录校验：查用户、比哈希、发 token
- [ ] 知道错误提示为什么不区分用户名错还是密码错
- [ ] 能说清本节 token 可伪造的缺陷
