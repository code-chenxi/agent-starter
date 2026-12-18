# 安全进阶（清单 阶段2 11-security）

> 官方：https://fastapi.tiangolo.com/advanced/security/

## 一句话

安全方案本质是特殊依赖：APIKey、HTTPBearer、OAuth2 各声明一种凭证长相，框架负责从请求里取、文档里展示。

## 核心要点

- **Security 是带声明的 Depends**：额外把安全方案写进 OpenAPI，文档页出现 Authorize 按钮
- **凭证位置三选一**：Header、Query、Cookie 各有 APIKey 类；密钥放 Header 最常见
- **取凭证与验凭证分开**：方案类只负责取出字符串，校验逻辑写在你的依赖函数里
- **auto_error 控制报错**：关掉后取不到凭证返回 None，自己决定抛 401 还是放行匿名
- **401 要带 WWW-Authenticate**：告诉客户端该用什么方式认证，规范要求
- **别自创凭证格式**：Bearer、Basic、APIKey 都是标准，客户端工具都认识

## 项目对照

对照 agent-starter：内部工具接口用 APIKeyHeader('X-API-Key')；用户登录走 OAuth2+JWT（阶段1 38节）；两者可并存，接口按需选依赖。

## 最小示例

```python
api_key = APIKeyHeader(name='X-API-Key')

def check(key: str = Security(api_key)):
    if key != os.environ['API_KEY']:
        raise HTTPException(401)
```

完整可运行示例：`examples/stage2/11_security.py`

## 易错提醒

- 密钥写死在代码里并提交
- 401 不带 WWW-Authenticate 头

## 自测题

1. Security 比 Depends 多什么？
   <details><summary>答案</summary>把安全方案声明进 OpenAPI。</details>
2. API Key 放哪最稳妥？
   <details><summary>答案</summary>Header，别放 query。</details>
3. auto_error=False 用在哪？
   <details><summary>答案</summary>可选鉴权/匿名放行。</details>
