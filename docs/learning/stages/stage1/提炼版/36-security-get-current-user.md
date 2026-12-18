# 获取当前用户：从 token 到用户对象（清单 阶段1 36-security-get-current-user）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/security-get-current-user/ 。配套示例：`examples/stage1/36_security_get_current_user.py`，详细版见 `../详细版/36-security-get-current-user.md`。

## 一句话理解

上一节路由只拿到 token 字符串。这一节把字符串翻译成**当前用户对象**，业务代码直接用 `current_user`，不用每个接口自己查用户。
做法是再写一层依赖：它依赖上一节的 `oauth2_scheme`，查假用户库，查不到抛 401。

## 核心要点

- **依赖可以套依赖**：`get_current_user` 自己声明 `Depends(oauth2_scheme)`，路由只声明 `Depends(get_current_user)`，FastAPI 按链依次执行。
- **用户模型与数据库模型分开**：对外返回的 `User` 不含密码字段；库里存的 `UserInDB` 多一个 `hashed_password`。响应模型过滤掉敏感字段，避免把密码哈希漏出去。
- **查不到用户抛 401**：token 对应用户不存在时抛 `HTTPException(401, detail="...", headers={"WWW-Authenticate": "Bearer"})`，不要返回 None 让路由自己判断。
- **再叠一层查状态**：`get_current_active_user` 依赖 `get_current_user`，额外检查 `disabled`，被禁用抛 400。权限、状态这类横切检查都这样叠。
- **路由签名变干净**：`current_user: Annotated[User, Depends(get_current_active_user)]` 一行，认证、查用户、查状态全在依赖链里完成。
- **本节 token 仍是假的**：token 还是用户名本身，查库只是拿它当 key。真伪校验在 37、38 节补上，但依赖链的结构从此定型。
- **类型标注让编辑器帮忙**：依赖函数标注返回 `User`，路由里 `current_user.username` 有补全和类型检查，和 Spring 里注入 Principal 的体验类似。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 将来做多用户会话时，`/agent` 需要知道「谁在说话」才能存各自的历史。
`current_user` 依赖就是入口：路由拿到用户对象后，会话记录、额度统计都挂在 `current_user.username` 上。

## 自测题

1. 为什么 User 和 UserInDB 要分两个模型？
2. token 对应用户不存在时应该返回什么？
3. disabled 检查为什么单独叠一层依赖？

<details><summary>答案</summary>

1. 对外模型不含密码哈希，防止响应把敏感字段漏出去。
2. 抛 401 并带 WWW-Authenticate: Bearer 头。
3. 状态检查与身份识别分离，需要时组合，不需要的接口不背这个限制。

</details>
