# OAuth2 与 JWT：带签名的 token

清单：[阶段1 38-security-oauth2-jwt](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/security/oauth2-jwt/

## 本节目标

- 能说清 JWT 的结构与签名防伪造原理
- 会签发带 exp 的 token 并在依赖里验签
- 知道无状态的代价与密钥管理要求

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **JWT 三段结构**：`header.payload.signature`，前两段是 base64 编码的 JSON（谁都能解码看），第三段是密钥签名。**JWT 不是加密，别往里放敏感信息。**
- **sub 与 exp**：payload 里 `sub` 是主体（用户名），`exp` 是过期时间戳。登录时写入，校验时读出并检查过期。
- **PyJWT 编解码**：`jwt.encode(payload, SECRET_KEY, algorithm="HS256")` 签发；`jwt.decode(token, SECRET_KEY, algorithms=["HS256"])` 验签加验过期，失败抛 `InvalidTokenError`。
- **密钥只放服务端**：`SECRET_KEY` 从环境变量读，绝不进代码仓库。密钥泄露等于任何人都能签发任意用户 token。
- **密码哈希换真算法**：示例用标准库 `hashlib.pbkdf2_hmac` 加随机盐存哈希，`hmac.compare_digest` 恒定时间比对；生产可用官方推荐的 pwdlib 等库。
- **过期要短**：access token 一般几十分钟到几小时。过期后客户端重新登录（或用 refresh token 换新，进阶话题）。
- **校验失败统一 401**：签名不对、过期、sub 缺失、用户不存在，全部同一个 401，不给攻击者区分失败原因的机会。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
def create_access_token(data: dict,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;expires_delta: timedelta | None = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;to_encode = data.copy()<br>
&nbsp;&nbsp;&nbsp;&nbsp;expire = datetime.now(timezone.utc) + expires_delta<br>
&nbsp;&nbsp;&nbsp;&nbsp;to_encode.update({<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">&quot;exp&quot;: expire</span>})<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">jwt.encode(to_encode, SECRET_KEY,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;algorithm=ALGORITHM)<br>
<br>
payload = <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">jwt.decode(token, SECRET_KEY,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;algorithms=[ALGORITHM])<br>
username = <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">payload.get(&quot;sub&quot;)</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">签发</b>：官方：登录成功签 JWT，SECRET_KEY 只存服务端，泄露等于全线失守</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">exp 过期</b>：过期时间写进 token，验签时自动校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">验签</b>：签名不对或过期抛 InvalidTokenError，转 401</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">sub</b>：主题字段放用户名，标准声明名别自创</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. JWT 的 payload 能放密码吗？为什么？
   <details><summary>看答案</summary>
   不能，前两段只是 base64 编码，谁都能解码读出。
   </details>
2. 服务端为什么不用存 token 就能认人？
   <details><summary>看答案</summary>
   验签通过即证明 token 由服务端签发且未被篡改，sub 里有用户名。
   </details>
3. SECRET_KEY 泄露后果是什么？
   <details><summary>看答案</summary>
   任何人可签发任意用户的有效 token，认证完全失效。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**JWT 带签名防伪造，exp 管过期，sub 放用户名**。无状态的代价是难吊销，密钥管理是生命线。
