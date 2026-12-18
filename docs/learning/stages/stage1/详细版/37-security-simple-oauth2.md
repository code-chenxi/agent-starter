# 简单 OAuth2：把登录校验补真（清单 阶段1 37-security-simple-oauth2）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/security-simple-oauth2/ 。配套示例：`examples/stage1/37_security_simple_oauth2.py`，提炼版见 `../提炼版/37-security-simple-oauth2.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

前两节的登录接口来者不拒。这一节把 35 的发 token 和 36 的查用户拼起来，并加上**密码校验**：密码不对不发 token。
密码在库里只存哈希，登录时把输入哈希后比对——本节用假哈希演示流程，38 节换真算法。

## 代码骨架（与配套示例对应）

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

## 把前两节拼起来

35 节给了发 token 的接口形状，36 节给了 token 换用户的依赖链。这一节做两件事：登录接口里加真实（形状上的）密码校验；其余原样复用。拼完就是一套能跑的认证，只是 token 还能伪造。学习顺序的用意正在于此：先理解结构，再逐个替换假零件。

## 密码校验的正确姿势

```python
record = fake_users_db.get(form.username)
if not record or fake_hash_password(form.password) != record["hashed_password"]:
    raise HTTPException(400, "用户名或密码不正确")
```

要点有三：查不到用户和密码不对走同一个分支、同一个文案；比对的是哈希不是明文；失败不发任何 token。真项目里哈希比对还要用恒定时间比较防时序攻击，成熟库（如 pwdlib、passlib）已处理好，别自己发明。

## 假哈希为什么危险

`fake_hash_password` 把明文拼在前缀后面，等于明文存储：拿到哈希就等于拿到密码。真哈希算法（bcrypt、argon2）是单向且故意慢的，爆破成本极高。38 节示例用标准库 `hashlib.pbkdf2_hmac` 加盐演示真哈希的形状，生产环境建议直接用官方推荐的密码哈希库。

## token 可伪造：本节的已知缺陷

登录再严格也没用，因为业务接口认的 token 就是用户名，攻击者跳过登录、自己拼 `Authorization: Bearer chenxi` 就进来了。这说明**认证强度取决于 token 的防伪能力**，不取决于登录校验多严。下一节 JWT 用服务端密钥签名，伪造不出有效签名，洞就堵上了。

## 示例验证点

配套示例验证：密码对登录成功并能访问 `/users/me`；密码错 400；用户不存在同样 400 且文案一致；不带 token 访问 401。跑的时候可以试着不登录直接拼 Bearer 头，亲眼确认那个洞存在，学 38 节时就知道签名在防什么。

## 对照前两节：还剩哪些假零件

把 35–37 三节叠起来看，认证链路的完成度一目了然：

| 环节 | 35 节 | 36 节 | 37 节 | 还缺什么 |
|---|---|---|---|---|
| 登录接口形状 | ✅ | — | ✅ | — |
| 密码校验 | ❌ 来者不拒 | — | ✅ 比哈希 | 哈希是假的 |
| token 换用户 | ❌ 只有字符串 | ✅ 依赖链 | ✅ 复用 | — |
| token 防伪 | ❌ | ❌ | ❌ 仍是用户名 | JWT 签名（38 节） |
| 禁用检查 | ❌ | ✅ | 可复用 | — |

这种「先搭结构、再换假零件」的学法有个好处：每节只引入一个新概念，代码增量小。真做项目时顺序可以压缩，但脑子里要清楚每一层在防什么、没防什么，否则容易把演示代码当生产代码。

## 常见坑

- 明文存密码或用可逆「加密」存密码，泄露即全军覆没。
- 登录错误文案区分用户名/密码，帮助攻击者枚举账号。
- 以为登录校验严就安全，忽略 token 本身可伪造。
- 自己发明哈希算法——用成熟库，参数按官方推荐。

## 落到 agent-starter

agent-starter 自用阶段可以先上这套：单用户、密码哈希放环境变量，`/agent` 加认证依赖，防的是公网扫描器乱调接口烧额度。
但只要准备给别人用或绑真实模型 Key，就必须先完成 38 节的 JWT 签名和真哈希，否则 token 伪造等于大门敞开。
自用阶段也要留意：服务若绑了公网可达的地址，扫描器会来试接口，
至少把密码设强、服务只监听内网或走隧道，别把演示配置裸奔在公网上。

## 本章自检

1. 登录校验三步是什么？
2. 为什么说认证强度取决于 token 防伪？
3. 真密码哈希应选什么？

<details><summary>答案</summary>

1. 查用户、比密码哈希、成功才发 token。
2. 业务接口只认 token，token 可伪造则登录校验形同虚设。
3. bcrypt/argon2 等成熟算法与库，不自创。

</details>
