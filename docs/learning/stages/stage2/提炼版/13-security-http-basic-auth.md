# HTTP 基本认证（清单 阶段2 13-security-http-basic-auth）

> 官方：https://fastapi.tiangolo.com/advanced/security-http-basic-auth/

## 一句话

HTTPBasic 是最古老的认证：浏览器弹窗输账号密码，base64 编码随请求发——只配 HTTPS，只适合内部小工具。

## 核心要点

- **base64 不是加密**：凭证等于明文，必须 HTTPS，否则等于广播密码
- **compare_digest 比对**：secrets.compare_digest 防时序攻击，别用 == 比密码
- **浏览器原生弹窗**：401+WWW-Authenticate: Basic 触发浏览器登录框，无需前端页面
- **无状态无登出**：每请求都带凭证，浏览器缓存后很难主动登出
- **适用面窄**：内部面板、临时保护文档页可以；正式用户系统用 OAuth2/JWT
- **密码别明文存**：服务端存哈希（如 bcrypt/argon2），比对时验哈希

## 项目对照

对照 agent-starter：部署到服务器后想临时保护 /docs，用 HTTPBasic 挡一层最快；正式产品登录不要用它。

## 最小示例

```python
security = HTTPBasic()

def auth(cred=Depends(security)):
    ok = secrets.compare_digest(cred.username, 'admin')
    ok &= secrets.compare_digest(cred.password, PW)
    if not ok: raise HTTPException(401, headers={'WWW-Authenticate': 'Basic'})
```

完整可运行示例：`examples/stage2/13_security_http_basic_auth.py`

## 易错提醒

- http 明文下用 Basic，密码裸奔
- 用 == 比对密码

## 自测题

1. Basic 凭证怎么编码？
   <details><summary>答案</summary>base64，等于明文，必须 HTTPS。</details>
2. 为什么不用 == 比密码？
   <details><summary>答案</summary>时序攻击，用 compare_digest。</details>
3. 触发浏览器弹窗靠什么？
   <details><summary>答案</summary>401 + WWW-Authenticate: Basic。</details>
