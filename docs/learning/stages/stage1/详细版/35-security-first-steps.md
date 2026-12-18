# 安全第一步：OAuth2 密码模式的骨架（清单 阶段1 35-security-first-steps）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/security-first-steps/ 。配套示例：`examples/stage1/35_security_first_steps.py`，提炼版见 `../提炼版/35-security-first-steps.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

这一节先不验真假，只把 OAuth2 密码模式的**形状**搭出来：客户端拿用户名密码换 token，之后每个请求在请求头里带 token。
理解形状之后，后面三节才逐步把假 token 换成真校验、真哈希、真 JWT。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

## 先分清两个角色：发 token 的和验 token 的

OAuth2 密码模式里有两类接口，职责完全不同：

- **`/token`**：只在登录时调一次，收用户名密码，验对了发一个 token。
- **业务接口**（如 `/items/`）：每次调用都带 token，服务端只认 token，不再看密码。

好处是密码只在登录时出现一次，之后流转的是可过期、可吊销的 token。类比 Spring Security：`/token` 相当于登录过滤器，业务接口前的校验相当于 `Authorization` 过滤器链，只是 FastAPI 把它写成了依赖注入。

## OAuth2PasswordBearer 做了三件事

```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
```

1. 它是一个可调用对象，能当依赖用：从 `Authorization` 头解析出 `Bearer` 后面的字符串。
2. 它向 OpenAPI 声明安全方案，文档页因此出现 Authorize 按钮，知道该去 `token` 这个地址登录。
3. 头缺失或格式不对时，它直接抛 401，不用你在每个路由里手写判断。

注意 `tokenUrl="token"` 是相对路径，相对于应用根；如果登录接口挂在 `/api/token`，这里就要写全。

## 登录接口：OAuth2PasswordRequestForm

```python
@app.post("/token")
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    return {"access_token": form.username, "token_type": "bearer"}
```

`OAuth2PasswordRequestForm` 是 FastAPI 预置的表单模型，除了 `username`、`password` 还有可选的 `scope`、`client_id` 等字段。它必须用 `Depends()` 注入，因为它本质是表单参数的集合。客户端提交时用表单编码（`data=`），不是 JSON（`json=`），这是新手最常踩的坑：用 JSON 发会收到 422。

## 受保护接口长什么样

```python
@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}
```

路由函数拿到的 `token` 只是字符串，还没验真假、也不知道它属于谁。下一节（36）就是把这个字符串换成「当前用户对象」。先记住分层：**抽 token** 和 **认用户** 是两步，FastAPI 用依赖链把它们串起来。

## 用 TestClient 走完整流程

配套示例用 TestClient 演示三步：不带头访问 `/items/` 得 401；表单登录 `/token` 拿到 token；带 `Authorization: Bearer <token>` 再访问得 200。自己跑一遍，比看图更能记住请求头长什么样。真实项目里登录接口还必须走 HTTPS，否则密码和 token 在网络上是明文。

## 常见坑

- 用 JSON 提交登录表单，收到 422——必须表单编码，TestClient 里用 `data=` 不是 `json=`。
- `tokenUrl` 写错路径，接口本身能用但文档页 Authorize 按钮调不通。
- 把本节的假 token（用户名本身）当真方案上线，等于没做认证。
- 以为 `OAuth2PasswordBearer` 会验 token 真假——它只负责抽取，校验是你的依赖函数的事。

## 落到 agent-starter

agent-starter 后续接真实模型 API 后，`/agent` 每次调用都花钱，认证是防刷的第一道门。落地方案：
加 `/token` 登录接口（用户先写死在配置里也行），`/agent` 和未来的会话接口加 token 依赖，`/health` 保持公开给探活。这一节先把骨架搭对，校验逻辑按 36–38 节逐步补真。

## 本章自检

1. `OAuth2PasswordBearer` 和 `OAuth2PasswordRequestForm` 分别用在哪类接口？
2. 登录成功返回的两个字段名为什么不能改？
3. token 放在请求哪里、什么格式？

<details><summary>答案</summary>

1. 前者用在业务接口抽 token，后者用在登录接口收用户名密码表单。
2. OAuth2 规范固定为 access_token 和 token_type，客户端与文档页按此解析。
3. Authorization 请求头，格式 Bearer 加空格加 token。

</details>
