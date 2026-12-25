# 响应 Cookie

清单：[阶段2 07-response-cookies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-cookies/（MIT 许可）

## 本节目标

- 能种 httponly 登录 Cookie 并删除
- 说清三个安全开关各防什么
- 知道 Cookie 只放不透明值

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **set_cookie 在 Response 上**：注入 Response 参数或直接返回响应对象时调用
- **httponly 防 JS 读取**：登录 Cookie 必开，XSS 也偷不走
- **samesite 防 CSRF**：Lax 是常用默认，跨站嵌入才需要 None+Secure
- **secure 只走 HTTPS**：生产必开，本地 http 调试时开了会存不上
- **delete_cookie 要对齐参数**：path/domain 不一致删不掉，是经典坑
- **Cookie 不是保险箱**：明文存浏览器，敏感数据只放不透明 id 或签名值

</details>

## 最小示例

```python
@app.post('/login')
def login(response: Response):
    response.set_cookie('session', 'abc', httponly=True, samesite='lax')
    return {'ok': True}
```

完整可运行示例：`examples/stage2/07_response_cookies.py`

## 项目对照（agent-starter）

对照 agent-starter：将来加登录时，refresh token 放 httponly Cookie，access token 走 Authorization 头；记住上次选的模型这种偏好可放普通 Cookie。

## 一问一答（自测题）

**问**：httponly 防什么？

<details><summary>看答案</summary>
JS 读取，缓解 XSS 偷 Cookie。
</details>

**问**：本地调试 Cookie 存不上先查什么？

<details><summary>看答案</summary>
是不是开了 secure 却在 http 下。
</details>

**问**：删不掉 Cookie 常见原因？

<details><summary>看答案</summary>
path/domain 与设置时不一致。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

response.set_cookie 把状态种回浏览器：登录态、偏好、会话 id 都靠它，httponly/samesite/secure 三个开关决定安不安全。

- 登录 Cookie 没开 httponly
- 本地 http 开 secure，死活存不上还查不出原因
