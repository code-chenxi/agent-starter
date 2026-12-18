# 简单 OAuth2：把登录校验补真（清单 阶段1 37-security-simple-oauth2）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/security-simple-oauth2/ 。配套示例：`examples/stage1/37_security_simple_oauth2.py`，详细版见 `../详细版/37-security-simple-oauth2.md`。

## 一句话理解

前两节的登录接口来者不拒。这一节把 35 的发 token 和 36 的查用户拼起来，并加上**密码校验**：密码不对不发 token。
密码在库里只存哈希，登录时把输入哈希后比对——本节用假哈希演示流程，38 节换真算法。

## 核心要点

- **登录三步**：按用户名查库 → 校验密码哈希 → 都对才发 token。任何一步失败都返回同样的错误，不泄露是哪一步错。
- **密码只存哈希**：库里存 `hashed_password`，永远不存明文。即使数据库泄露，攻击者拿到的也不是能直接登录的密码。
- **本节哈希是假的**：`fake_hash_password` 只是加前缀，毫无安全性，纯粹演示「存哈希、比哈希」的形状。真项目用 bcrypt/argon2 类算法（38 节）。
- **登录失败用 400**：官方示例对用户名或密码错误返回 400 + `Incorrect username or password`，文案不区分两者，防枚举。
- **token 仍是用户名**：发出去的 token 还是用户名本身，所以知道用户名就能绕过登录直接伪造——这是本节故意留的洞，38 节用 JWT 签名堵上。
- **完整链路跑通**：登录拿 token → 带头访问 `/users/me` → 依赖链查用户查状态。至此认证的骨架和血肉齐了，只差 token 防伪。
- **scope 先不碰**：OAuth2 的权限范围（scope）在进阶阶段讲，本节先把身份认证做对，授权是另一层。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 若先做个单用户版本自用，这套就够了：配置里放一个用户和密码哈希，
`/token` 校验后发 token，`/agent` 带依赖。但 token 可伪造的洞必须在对外前用 38 节的 JWT 堵上。

## 自测题

1. 为什么库里只存密码哈希不存明文？
2. 登录失败为什么不区分用户名错还是密码错？
3. 本节方案最大的洞是什么？

<details><summary>答案</summary>

1. 数据库泄露时攻击者拿不到可直接登录的明文密码。
2. 防止攻击者枚举哪些用户名存在。
3. token 就是用户名，知道用户名即可伪造，绕过登录。

</details>
