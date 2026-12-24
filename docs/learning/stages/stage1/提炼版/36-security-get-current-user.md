# 获取当前用户：从 token 到用户对象

清单：[阶段1 36-security-get-current-user](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/security/get-current-user/

## 本节目标

- 能画出 token → 当前用户的依赖链
- 会写 get_current_user 并注入接口
- 知道 401 为什么要带 WWW-Authenticate 头

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **依赖可以套依赖**：`get_current_user` 自己声明 `Depends(oauth2_scheme)`，路由只声明 `Depends(get_current_user)`，FastAPI 按链依次执行。
- **用户模型与数据库模型分开**：对外返回的 `User` 不含密码字段；库里存的 `UserInDB` 多一个 `hashed_password`。响应模型过滤掉敏感字段，避免把密码哈希漏出去。
- **查不到用户抛 401**：token 对应用户不存在时抛 `HTTPException(401, detail="...", headers={"WWW-Authenticate": "Bearer"})`，不要返回 None 让路由自己判断。
- **再叠一层查状态**：`get_current_active_user` 依赖 `get_current_user`，额外检查 `disabled`，被禁用抛 400。权限、状态这类横切检查都这样叠。
- **路由签名变干净**：`current_user: Annotated[User, Depends(get_current_active_user)]` 一行，认证、查用户、查状态全在依赖链里完成。
- **本节 token 仍是假的**：token 还是用户名本身，查库只是拿它当 key。真伪校验在 37、38 节补上，但依赖链的结构从此定型。
- **类型标注让编辑器帮忙**：依赖函数标注返回 `User`，路由里 `current_user.username` 有补全和类型检查，和 Spring 里注入 Principal 的体验类似。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def get_current_user(token: Annotated[str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Depends(oauth2_scheme)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;user = fake_decode_token(token)<br>
&nbsp;&nbsp;&nbsp;&nbsp;if not user:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;raise HTTPException(status_code=401,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detail=&quot;Invalid authentication credentials&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">headers={&quot;WWW-Authenticate&quot;: &quot;Bearer&quot;}</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return user<br>
<br>
@app.get(&quot;/users/me&quot;)<br>
async def read_users_me(current_user: Annotated[User,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(get_current_user)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return current_user
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">第一层：抽 token</b>：依赖链分层：抽取、解码查用户、业务使用各管一件事</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">401 带头</b>：官方：401 必须带 WWW-Authenticate 头告诉客户端认证方式</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">注入当前用户</b>：接口直接拿到用户对象，约等于 Spring 的 @AuthenticationPrincipal</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. 为什么 User 和 UserInDB 要分两个模型？
   <details><summary>看答案</summary>
   对外模型不含密码哈希，防止响应把敏感字段漏出去。
   </details>
2. token 对应用户不存在时应该返回什么？
   <details><summary>看答案</summary>
   抛 401 并带 WWW-Authenticate: Bearer 头。
   </details>
3. disabled 检查为什么单独叠一层依赖？
   <details><summary>看答案</summary>
   状态检查与身份识别分离，需要时组合，不需要的接口不背这个限制。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**依赖链把 token 变成当前用户对象注入接口**。401 带 WWW-Authenticate 头，禁用用户检查单独一层。
