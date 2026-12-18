# 安全第一步：OAuth2 密码模式的骨架（清单 阶段1 35-security-first-steps）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/security-first-steps/ 。配套示例：`examples/stage1/35_security_first_steps.py`，详细版见 `../详细版/35-security-first-steps.md`。

## 一句话理解

这一节先不验真假，只把 OAuth2 密码模式的**形状**搭出来：客户端拿用户名密码换 token，之后每个请求在请求头里带 token。
理解形状之后，后面三节才逐步把假 token 换成真校验、真哈希、真 JWT。

## 核心要点

- **OAuth2PasswordBearer 声明 token 从哪来**：`OAuth2PasswordBearer(tokenUrl="token")` 告诉 FastAPI 和文档页：登录接口在 `/token`，token 放在 `Authorization: Bearer <token>` 头里。
- **它本身是一个依赖**：把 `token: Annotated[str, Depends(oauth2_scheme)]` 写进路由参数，FastAPI 自动从请求头抽 token；没带头直接 401，路由函数根本不执行。
- **登录接口收的是表单不是 JSON**：`/token` 用 `OAuth2PasswordRequestForm`，字段固定叫 `username`、`password`，按 `application/x-www-form-urlencoded` 提交，这是 OAuth2 规范定的，别改名。
- **返回格式也是规范定的**：登录成功返回 `{"access_token": ..., "token_type": "bearer"}`，字段名不能自创，前端和文档页的 Authorize 按钮都按这个格式解析。
- **本节 token 是假的**：示例里直接把用户名当 token 发回去，纯粹演示流程；任何人猜到用户名就能冒充，绝不能这样上线。
- **文档页能直接试**：打开 `/docs` 点 Authorize，填用户名密码，Swagger UI 会自动调 `/token` 并给后续请求带上头——这正是 `tokenUrl` 声明的作用。
- **401 与 WWW-Authenticate**：没带或带错 token 时返回 401，并带 `WWW-Authenticate: Bearer` 头告诉客户端该用什么方式认证。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 现在的 `/agent` 谁都能调。真要对外提供服务，第一步就是给它套上这层：先 `/token` 换 token，
`/agent` 参数里加 `Depends(oauth2_scheme)`，没 token 的请求在进路由前就被 401 拦下，模型调用的费用不会被陌生人刷。

## 自测题

1. `/token` 为什么收表单而不是 JSON？
2. 请求没带 Authorization 头会发生什么？
3. 本节把用户名当 token 有什么问题？

<details><summary>答案</summary>

1. OAuth2 密码模式规范规定用表单编码，字段名固定 username/password。
2. 依赖直接返回 401，路由函数不执行。
3. token 可猜测、可伪造，等于没有认证，只能演示流程。

</details>
