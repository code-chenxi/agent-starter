# 获取当前用户：从 token 到用户对象（清单 阶段1 36-security-get-current-user）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/security-get-current-user/ 。配套示例：`examples/stage1/36_security_get_current_user.py`，提炼版见 `../提炼版/36-security-get-current-user.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

上一节路由只拿到 token 字符串。这一节把字符串翻译成**当前用户对象**，业务代码直接用 `current_user`，不用每个接口自己查用户。
做法是再写一层依赖：它依赖上一节的 `oauth2_scheme`，查假用户库，查不到抛 401。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    user = fake_users_db.get(token)  # 本节 token 就是用户名
    if not user:
        raise HTTPException(401, "无效的认证凭据",
                            headers={"WWW-Authenticate": "Bearer"})
    return User(**user)

async def get_current_active_user(
        current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.disabled:
        raise HTTPException(400, "用户已被禁用")
    return current_user

@app.get("/users/me")
async def read_me(current_user: Annotated[User, Depends(get_current_active_user)]):
    return current_user
```

## 依赖链：三层各管一件事

这一节的结构值得背下来，因为后面所有认证代码都长这样：

1. `oauth2_scheme`：从请求头抽 token 字符串。
2. `get_current_user`：拿 token 查用户，查不到 401，返回 `User`。
3. `get_current_active_user`：检查用户是否被禁用，禁用 400。

每层只做一件事，FastAPI 负责按依赖关系排序执行。类比 Spring：这相当于把一串 Filter/Interceptor 拆成可组合的函数，还能通过类型标注把结果注入路由参数。

## 假用户库与两个模型

```python
class User(BaseModel):
    username: str
    email: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str
```

`UserInDB` 继承 `User` 并多一个密码哈希字段。查库拿到的是含哈希的记录，转成 `User` 再往外传，哈希在依赖层就被剥掉。配合路由的 `response_model=User` 双保险，响应里永远不会出现密码字段——这是 17、18 节响应模型在安全场景的实际用途。

## 401 异常要带头

```python
raise HTTPException(
    status_code=401,
    detail="无效的认证凭据",
    headers={"WWW-Authenticate": "Bearer"},
)
```

`WWW-Authenticate` 头告诉客户端「请用 Bearer 方式认证」，是 HTTP 规范对 401 的要求，浏览器和客户端库会据此决定要不要弹登录框。detail 文案别泄露细节：不要区分「用户不存在」和「密码错误」，统一说凭据无效，防止枚举用户名。

## 禁用检查为什么是 400

用户身份是真的（token 有效），只是状态不允许使用，这不是「未认证」，所以官方示例用 400 而不是 401。区分状态码语义能让前端做出正确反应：401 跳登录页，400 提示账号被禁用。你的项目里如果还有「额度用完」「未开通权限」，也可以沿这个思路分层加依赖。

## 跑一遍配套示例

示例里有三个假用户：正常用户、被禁用用户。验证点：正常 token 访问 `/users/me` 返回用户信息且不含密码字段；禁用用户得 400；不存在的 token 得 401。注意示例的 token 仍是用户名，所以「伪造」一个存在的用户名就能通过——这正是下一节要解决的。

## 常见坑

- 直接把含 `hashed_password` 的记录当响应返回，哈希泄露后可被离线爆破。
- 401 不带 `WWW-Authenticate` 头，不符合规范，部分客户端行为异常。
- 在每个路由里重复写查用户逻辑，而不是抽成依赖——改一处漏三处。
- detail 里区分「用户不存在/密码错」，给攻击者枚举用户名的机会。

## 落到 agent-starter

agent-starter 做会话历史时，数据表必然带 `username` 列。路由通过 `current_user` 依赖拿到身份后，
查询一律加 `WHERE username = current_user.username`，天然隔离各用户数据。这一层依赖写好，后面加角色权限（管理员看全部会话）也只是再叠一个依赖，不动路由签名。

## 本章自检

1. 依赖链三层分别负责什么？
2. 为什么禁用返回 400 而不是 401？
3. 响应里防密码哈希泄露有哪两道保险？

<details><summary>答案</summary>

1. 抽 token、查用户、查禁用状态。
2. 身份有效但状态不允许，不是未认证。
3. 依赖层转成不含哈希的 User 模型，路由再用 response_model 过滤。

</details>
