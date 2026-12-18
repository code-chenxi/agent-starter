# OAuth2 与 JWT：带签名的 token（清单 阶段1 38-security-oauth2-jwt）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/security-oauth2-jwt/ 。配套示例：`examples/stage1/38_security_oauth2_jwt.py`，提炼版见 `../提炼版/38-security-oauth2-jwt.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

JWT 解决上一节的伪造洞：token 里装着用户名和过期时间，并用**只有服务端知道的密钥签名**，改任何一处签名就对不上。
服务端不用存 token，验签通过就认人——这叫无状态认证，横向扩容时不用共享会话存储。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
import jwt
from datetime import datetime, timedelta, timezone

SECRET_KEY = "本地演示密钥-生产从环境变量读"
ALGORITHM = "HS256"

def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "无效的认证凭据",
                            headers={"WWW-Authenticate": "Bearer"})
    ...
```

## JWT 长什么样

一个 JWT 是三段 base64 用点连接：头部声明算法（如 HS256）、载荷装声明（`sub` 用户名、`exp` 过期时间）、签名是前两段加密钥算出的 HMAC。关键认知：**签名保证没被篡改，不保证内容保密**。把 token 粘到解码工具里 payload 一目了然，所以只放用户标识和过期时间这类非敏感信息。

## 签发：登录成功时

```python
def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode({"sub": username, "exp": expire}, SECRET_KEY, algorithm="HS256")
```

时间必须带时区（`timezone.utc`），裸 `datetime.now()` 在不同时区部署时会算错过期。官方教程把过期分钟数做成配置项，方便按环境调整。登录接口其余部分和 37 节相同：查用户、验密码哈希、成功发 token，只是 token 从用户名换成了 JWT。

## 校验：依赖里验签

```python
try:
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    username: str | None = payload.get("sub")
    if username is None:
        raise credentials_exception
except jwt.InvalidTokenError:
    raise credentials_exception
```

`jwt.decode` 一步完成验签和验过期，任何问题抛 `InvalidTokenError` 的子类。`algorithms` 必须显式传列表，防算法混淆攻击。验签通过后再按 `sub` 查用户（用户可能已被删或禁用，所以查库这步不能省）。

## 密码哈希：加盐的真算法

示例用标准库演示真哈希的形状：每个用户随机生成盐，`hashlib.pbkdf2_hmac("sha256", password, salt, 100_000)` 迭代十万次，存 `盐:哈希`；校验时用同样的盐重算，`hmac.compare_digest` 恒定时间比对。生产环境直接用成熟库（如官方教程的 pwdlib + argon2/bcrypt），原理相同：单向、加盐、故意慢。

## 无状态的代价

JWT 不存服务端，好处是扩容简单；代价是**签发后难以吊销**：用户改密码、被封禁，已发 token 在过期前仍然有效（除非校验时查库看状态，示例正是这样兜底的）。所以过期时间要短，敏感操作可要求重新输入密码。需要即时吊销的场景用服务端会话或黑名单，那是进阶取舍。

## 示例验证点

配套示例验证四件事：正确密码登录拿到 JWT 并访问成功；篡改 token 任意字符后 401；用错误密钥签的 token 401；过期 token（示例直接签一个已过期的）401。自己动手改一位字符看它被拒，比读十遍「签名防篡改」管用。

## 常见坑

- 把敏感信息放进 JWT payload，以为签名等于加密。
- `SECRET_KEY` 硬编码进仓库，泄露后所有 token 可伪造；必须走环境变量且足够随机。
- 过期时间用无时区的本地时间，换部署时区就误判。
- `jwt.decode` 不传 `algorithms` 或传错，引入算法混淆风险。
- token 过期设太长（如 30 天），泄露后长期可用。

## 落到 agent-starter

agent-starter 的完整认证落地方案到此齐了：`.env` 放 `SECRET_KEY` 与用户密码哈希，`/token` 登录签发 30 分钟 JWT，
`/agent` 与会话接口用 `get_current_user` 依赖验签并查用户状态，`/health` 公开。后续加多用户时用户表进数据库（41 节），依赖链结构不变。

## 本章自检

1. JWT 三段分别是什么？
2. 验签通过后为什么还要查库？
3. JWT 难以吊销怎么缓解？

<details><summary>答案</summary>

1. 头部（算法）、载荷（sub/exp 等声明）、签名。
2. 用户可能已被删除或禁用，token 本身不反映最新状态。
3. 短过期时间，校验时查用户状态，敏感操作重新验密码。

</details>
