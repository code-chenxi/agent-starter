# HTTPS（清单 阶段3 03-https）

官方链接：https://fastapi.tiangolo.com/deployment/https/

## 1. HTTPS 解决什么问题

普通 HTTP 是明文：同一网络里的人能看到请求内容，也能篡改响应，还能冒充服务器。HTTPS 在 HTTP 外包一层 TLS，提供三重保护：

- **加密**：内容只有两端能读；
- **完整性**：传输中被改动会被发现；
- **身份认证**：证书由受信任机构签发，证明域名确实属于持有者。

浏览器对非 HTTPS 站点的警告越来越严，地理位置、安全 Cookie、Service Worker 等功能直接要求 HTTPS。可以说**没有 HTTPS 的公网服务是不合格的**。

## 2. TLS 终止在哪里

主流架构是 TLS 终止在应用之前的反向代理层：

```text
浏览器 ──HTTPS(443)──▶ Nginx/Caddy（持证书，解密）──HTTP(8000,内网)──▶ Uvicorn/FastAPI
```

好处：证书管理集中、应用不用管加密、一个代理可挂多个服务。托管平台同理，平台边缘终止 TLS。

也可以让 Uvicorn 直接带证书跑 HTTPS（`--ssl-keyfile/--ssl-certfile`），适合内网/练手，但生产公网一般不这么做：证书续期、HTTP 跳转、静态文件等都要自己处理。

## 3. 证书从哪来

- **Let's Encrypt**：免费、自动化，90 天有效期靠自动续期；
- **Caddy**：配置里写域名就自动申请续期，体验最省心；
- **Nginx + certbot**：经典组合，certbot 负责申请并改配置；
- **云平台托管证书**：在控制台绑定域名即可。

Caddy 最小配置长这样：

```text
api.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

就这一段，Caddy 自动搞定证书、续期与 HTTP→HTTPS 跳转。

## 4. 代理之后的注意事项

应用看到的是代理转发的 HTTP 请求，需要靠转发头还原真实信息：

- `X-Forwarded-Proto: https`：原始协议；
- `X-Forwarded-For`：真实客户端 IP；
- Uvicorn 需加 `--proxy-headers`（并限定信任的代理）才采信这些头。

否则应用生成的重定向链接可能是 `http://`，造成混合内容或跳转循环。安全提醒：**只信任自己代理传来的头**，否则用户可伪造 IP 绕过限流。

## 5. 本地开发怎么练

- 用 `mkcert` 生成本机受信任的自签名证书练完整流程；
- 或直接用 HTTP 开发、上线靠平台/代理开 HTTPS，两边代码不变；
- 注意 Cookie 的 `Secure` 属性：HTTPS 下设置后，本地 HTTP 调试时浏览器不发送，容易误判登录失效。

## 6. 与本项目的关系

starter 部署时：托管平台路线 HTTPS 零配置；手动路线在 Caddy/Nginx 层配。应用代码要做的是：信任代理头配置正确、不硬编码 `http://` 链接、敏感接口不假设「内网就安全」。

## 常见坑

- **证书过期没续上**：自动续期没配好，某天全站打不开；用 Caddy/平台托管可避免。
- **混合内容**：页面 HTTPS 但接口/资源走 HTTP，浏览器直接拦截。
- **重定向循环**：应用以为是 HTTP 一直跳 HTTPS，代理又转回 HTTP，无限循环——多半是没信任 `X-Forwarded-Proto`。
- **把私钥提交进仓库**：私钥泄露等于证书作废，必须吊销重签。
- **自签名证书上生产**：浏览器全屏警告，用户根本进不来。

## 本章自检

- [ ] 能说清 HTTPS 的三重保护；
- [ ] 能画出 TLS 终止在代理层的架构；
- [ ] 知道 Let's Encrypt/Caddy/certbot 各自角色；
- [ ] 能解释 `--proxy-headers` 与转发头的作用与风险。

## 延伸：HSTS 与安全头

HTTPS 上线后，再加几个响应头把安全做满（通常在代理层统一加）：

- `Strict-Transport-Security: max-age=31536000`：告诉浏览器以后只用 HTTPS 访问，防降级攻击；
- `X-Content-Type-Options: nosniff`：禁止浏览器猜测内容类型；
- `X-Frame-Options: DENY`：禁止页面被嵌进 iframe，防点击劫持。

注意 HSTS 一旦下发，浏览器在有效期内拒绝 HTTP 访问该域名；证书出问题时连临时降级都做不到，所以确认 HTTPS 稳定后再开，并从小 max-age 试起。

## 延伸：验证 HTTPS 是否真的生效

- 浏览器打开站点看锁标志与证书详情（颁发者、有效期、域名匹配）；
- 命令行 `curl -I https://域名` 看状态码与跳转，`curl -I http://域名` 应 301 跳 HTTPS；
- 接口返回的链接、重定向地址应全是 https，出现 http 即混合内容隐患；
- 证书到期前有自动续期或告警，不要等过期当天才发现。
