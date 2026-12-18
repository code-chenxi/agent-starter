# OAuth2 与 JWT：带签名的 token（清单 阶段1 38-security-oauth2-jwt）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/security-oauth2-jwt/ 。配套示例：`examples/stage1/38_security_oauth2_jwt.py`，详细版见 `../详细版/38-security-oauth2-jwt.md`。

## 一句话理解

JWT 解决上一节的伪造洞：token 里装着用户名和过期时间，并用**只有服务端知道的密钥签名**，改任何一处签名就对不上。
服务端不用存 token，验签通过就认人——这叫无状态认证，横向扩容时不用共享会话存储。

## 核心要点

- **JWT 三段结构**：`header.payload.signature`，前两段是 base64 编码的 JSON（谁都能解码看），第三段是密钥签名。**JWT 不是加密，别往里放敏感信息。**
- **sub 与 exp**：payload 里 `sub` 是主体（用户名），`exp` 是过期时间戳。登录时写入，校验时读出并检查过期。
- **PyJWT 编解码**：`jwt.encode(payload, SECRET_KEY, algorithm="HS256")` 签发；`jwt.decode(token, SECRET_KEY, algorithms=["HS256"])` 验签加验过期，失败抛 `InvalidTokenError`。
- **密钥只放服务端**：`SECRET_KEY` 从环境变量读，绝不进代码仓库。密钥泄露等于任何人都能签发任意用户 token。
- **密码哈希换真算法**：示例用标准库 `hashlib.pbkdf2_hmac` 加随机盐存哈希，`hmac.compare_digest` 恒定时间比对；生产可用官方推荐的 pwdlib 等库。
- **过期要短**：access token 一般几十分钟到几小时。过期后客户端重新登录（或用 refresh token 换新，进阶话题）。
- **校验失败统一 401**：签名不对、过期、sub 缺失、用户不存在，全部同一个 401，不给攻击者区分失败原因的机会。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 对外提供 `/agent` 时就该用这套：JWT 验签在依赖层完成，路由只管业务。
密钥放 `.env`（和模型 Key 同级管理），token 过期 30 分钟，刷接口的脚本拿不到密钥就伪造不了。

## 自测题

1. JWT 的 payload 能放密码吗？为什么？
2. 服务端为什么不用存 token 就能认人？
3. SECRET_KEY 泄露后果是什么？

<details><summary>答案</summary>

1. 不能，前两段只是 base64 编码，谁都能解码读出。
2. 验签通过即证明 token 由服务端签发且未被篡改，sub 里有用户名。
3. 任何人可签发任意用户的有效 token，认证完全失效。

</details>
