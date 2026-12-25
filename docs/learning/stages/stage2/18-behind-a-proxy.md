# 反向代理之后

清单：[阶段2 18-behind-a-proxy](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/behind-a-proxy/（MIT 许可）

## 本节目标

- 知道转发头默认不被信任、要用 --forwarded-allow-ips 指定可信 IP
- 能说清 X-Forwarded-For/Proto/Host 各保留什么
- 能用 --root-path 处理代理移除路径前缀的场景
- 知道 root_path 会生成 OpenAPI 的 server 且可关掉
- 能用 servers 声明额外的预发布与生产地址
