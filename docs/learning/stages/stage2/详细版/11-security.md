# 安全进阶（清单 阶段2 11-security）

> 官方：https://fastapi.tiangolo.com/advanced/security/
> 提炼版：`docs/learning/stages/stage2/提炼版/11-security.md`，示例：`examples/stage2/11_security.py`

## 这节解决什么问题

安全方案本质是特殊依赖：APIKey、HTTPBearer、OAuth2 各声明一种凭证长相，框架负责从请求里取、文档里展示。

对照 agent-starter：内部工具接口用 APIKeyHeader('X-API-Key')；用户登录走 OAuth2+JWT（阶段1 38节）；两者可并存，接口按需选依赖。

## 核心要点展开

- **Security 是带声明的 Depends**：额外把安全方案写进 OpenAPI，文档页出现 Authorize 按钮。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **凭证位置三选一**：Header、Query、Cookie 各有 APIKey 类；密钥放 Header 最常见。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **取凭证与验凭证分开**：方案类只负责取出字符串，校验逻辑写在你的依赖函数里。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **auto_error 控制报错**：关掉后取不到凭证返回 None，自己决定抛 401 还是放行匿名。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **401 要带 WWW-Authenticate**：告诉客户端该用什么方式认证，规范要求。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **别自创凭证格式**：Bearer、Basic、APIKey 都是标准，客户端工具都认识。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. APIKeyHeader 最小鉴权

声明 header 名，依赖函数里比对密钥。密钥从环境变量读，别写死在代码里提交进仓库。

```python
api_key = APIKeyHeader(name='X-API-Key')

def check(key: str = Security(api_key)):
    if key != os.environ['API_KEY']:
        raise HTTPException(401)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. Bearer 与 OAuth2 的关系

HTTPBearer 只取 token 不管怎么发；OAuth2PasswordBearer 还声明 tokenUrl，文档页能走完整登录流程。自己发 JWT 时用后者体验更好。

```python
oauth2 = OAuth2PasswordBearer(tokenUrl='token')
# 文档页 Authorize -> 输账号密码 -> 自动带 Bearer
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. auto_error=False 做可选鉴权

允许匿名访问、登录用户多看一点内容的场景：取不到 token 不报错，函数里分支处理。

```python
scheme = HTTPBearer(auto_error=False)
def maybe_user(cred=Security(scheme)):
    return cred.credentials if cred else None
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **密钥写死在代码里并提交**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **401 不带 WWW-Authenticate 头**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **把 API Key 放 query 参数，进了日志和浏览器历史**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **以为声明了 Security 就自动校验——校验逻辑要自己写**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：内部工具接口用 APIKeyHeader('X-API-Key')；用户登录走 OAuth2+JWT（阶段1 38节）；两者可并存，接口按需选依赖。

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

- [ ] 能用 APIKeyHeader 保护接口
- [ ] 分清取凭证与验凭证
- [ ] 知道可选鉴权怎么写
- [ ] 示例 `examples/stage2/11_security.py` 能独立跑通并看懂每条断言
