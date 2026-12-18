# HTTP 基本认证（清单 阶段2 13-security-http-basic-auth）

> 官方：https://fastapi.tiangolo.com/advanced/security-http-basic-auth/
> 提炼版：`docs/learning/stages/stage2/提炼版/13-security-http-basic-auth.md`，示例：`examples/stage2/13_security_http_basic_auth.py`

## 这节解决什么问题

HTTPBasic 是最古老的认证：浏览器弹窗输账号密码，base64 编码随请求发——只配 HTTPS，只适合内部小工具。

对照 agent-starter：部署到服务器后想临时保护 /docs，用 HTTPBasic 挡一层最快；正式产品登录不要用它。

## 核心要点展开

- **base64 不是加密**：凭证等于明文，必须 HTTPS，否则等于广播密码。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **compare_digest 比对**：secrets.compare_digest 防时序攻击，别用 == 比密码。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **浏览器原生弹窗**：401+WWW-Authenticate: Basic 触发浏览器登录框，无需前端页面。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **无状态无登出**：每请求都带凭证，浏览器缓存后很难主动登出。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **适用面窄**：内部面板、临时保护文档页可以；正式用户系统用 OAuth2/JWT。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **密码别明文存**：服务端存哈希（如 bcrypt/argon2），比对时验哈希。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 最小实现

HTTPBasic() 依赖取出 credentials.username/password，compare_digest 双比对，失败抛 401 并带 WWW-Authenticate: Basic。

```python
security = HTTPBasic()

def auth(cred=Depends(security)):
    ok = secrets.compare_digest(cred.username, 'admin')
    ok &= secrets.compare_digest(cred.password, PW)
    if not ok: raise HTTPException(401, headers={'WWW-Authenticate': 'Basic'})
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 为什么用 compare_digest

普通 == 遇到第一个不同字符就返回，响应时间泄露正确前缀长度。compare_digest 恒定时间比对，专为密钥设计。

```python
import secrets
secrets.compare_digest(given, expected)  # 恒定时间
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 边界与替代

Basic 没有过期、没有 scope、登出困难。用户量一上来就换 OAuth2 密码模式+JWT（阶段1 35-38节）。

```python
# 内部工具: HTTPBasic 够用
# 正式产品: OAuth2 + JWT
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **http 明文下用 Basic，密码裸奔**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **用 == 比对密码**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **401 忘了 WWW-Authenticate，浏览器不弹窗**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **把 Basic 当正式登录方案长期用**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：部署到服务器后想临时保护 /docs，用 HTTPBasic 挡一层最快；正式产品登录不要用它。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能写 HTTPBasic 保护接口
- [ ] 知道 compare_digest 的原因
- [ ] 说清 Basic 的适用边界
- [ ] 示例 `examples/stage2/13_security_http_basic_auth.py` 能独立跑通并看懂每条断言
