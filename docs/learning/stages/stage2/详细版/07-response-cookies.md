# 响应 Cookie（清单 阶段2 07-response-cookies）

> 官方：https://fastapi.tiangolo.com/advanced/response-cookies/
> 提炼版：`docs/learning/stages/stage2/提炼版/07-response-cookies.md`，示例：`examples/stage2/07_response_cookies.py`

## 这节解决什么问题

response.set_cookie 把状态种回浏览器：登录态、偏好、会话 id 都靠它，httponly/samesite/secure 三个开关决定安不安全。

对照 agent-starter：将来加登录时，refresh token 放 httponly Cookie，access token 走 Authorization 头；记住上次选的模型这种偏好可放普通 Cookie。

## 核心要点展开

- **set_cookie 在 Response 上**：注入 Response 参数或直接返回响应对象时调用。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **httponly 防 JS 读取**：登录 Cookie 必开，XSS 也偷不走。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **samesite 防 CSRF**：Lax 是常用默认，跨站嵌入才需要 None+Secure。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **secure 只走 HTTPS**：生产必开，本地 http 调试时开了会存不上。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **delete_cookie 要对齐参数**：path/domain 不一致删不掉，是经典坑。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **Cookie 不是保险箱**：明文存浏览器，敏感数据只放不透明 id 或签名值。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 种与删

set_cookie(key, value, max_age=...) 控制寿命；delete_cookie(key) 发一个过期 Cookie 让浏览器清除。

```python
@app.post('/login')
def login(response: Response):
    response.set_cookie('session', 'abc', httponly=True, samesite='lax')
    return {'ok': True}
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 三个安全开关

httponly 挡 JS，secure 挡明文传输，samesite 挡跨站携带。登录态三件套：httponly=True, secure=True（生产）, samesite='lax'。

```python
response.set_cookie('session', v, httponly=True,
                    secure=True, samesite='lax', max_age=3600)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 读 Cookie

阶段1的 Cookie 参数或 request.cookies 都能读。种和读要对齐 path，默认 path='/' 一般够用。

```python
@app.get('/me')
def me(session: str | None = Cookie(default=None)): ...
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **登录 Cookie 没开 httponly**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **本地 http 开 secure，死活存不上还查不出原因**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **delete_cookie 的 path 与 set 时不一致**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **把用户敏感信息明文塞 Cookie**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：将来加登录时，refresh token 放 httponly Cookie，access token 走 Authorization 头；记住上次选的模型这种偏好可放普通 Cookie。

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

- [ ] 能种 httponly 登录 Cookie 并删除
- [ ] 说清三个安全开关各防什么
- [ ] 知道 Cookie 只放不透明值
- [ ] 示例 `examples/stage2/07_response_cookies.py` 能独立跑通并看懂每条断言
