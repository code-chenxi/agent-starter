# HTTPS（清单 阶段3 03-https）

官方链接：https://fastapi.tiangolo.com/deployment/https/

## 一句话

**HTTPS = HTTP + TLS 加密**：生产服务必须走 HTTPS，否则数据明文传输、浏览器报警、很多功能（如安全 Cookie）直接不可用。

## 要点

- **证书证明「你是你」并提供加密**：浏览器校验域名与证书匹配，中间人无法偷看/篡改。
- **常见做法是 TLS 终止在反向代理/平台层**：Nginx、Caddy 或云平台处理证书，FastAPI 本身跑 HTTP 在内网。
- **Let's Encrypt 提供免费证书**，Caddy/Traefik 能自动申请续期，手动 Nginx 常用 certbot。
- **应用要知道自己在代理之后**：靠 `X-Forwarded-Proto` 等头判断原始协议，生成重定向/链接时别丢 https。
- **本地开发可用自签名证书**练流程，但浏览器会报警，不能拿去生产。

## 项目对照

- 本仓库 starter 部署到托管平台时 HTTPS 由平台自动配；手动部署则要在 Nginx/Caddy 层配。
- Agent 接口会传用户问题与模型回复，**明文传输等于把对话内容广播**，HTTPS 是底线。
- 以后车联网项目远程控车指令更不能走明文。

## 常见误解

- 以为 HTTPS 只是「浏览器小锁好看」——它同时防窃听、防篡改、防冒充。
- 以为在 FastAPI 里塞证书文件是标准做法——**主流是代理层终止 TLS**，应用保持简单。

## 自测题

1. HTTPS 比 HTTP 多了哪三重保护？
2. 生产环境 TLS 通常终止在哪一层？
3. 应用在代理之后靠什么知道原始协议？

<details>
<summary>折叠答案</summary>

1. 防窃听（加密）、防篡改（完整性）、防冒充（证书校验身份）。
2. 反向代理或云平台层（Nginx/Caddy/托管平台），应用内网跑 HTTP。
3. 代理转发的 `X-Forwarded-Proto` 等请求头（需服务器信任代理头配置）。

</details>

## 示例

运行 `examples/stage3/03_https.py`：本地模拟生成 Caddy/Nginx 的 HTTPS 配置片段并解析证书字段概念，不申请真证书。
