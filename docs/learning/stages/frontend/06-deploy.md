# 06 部署

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/06-deploy/`。项目落点：`Dockerfile`、`compose.yaml`（后端只绑 `127.0.0.1:8000`）、`app/core/config.py` 的 `AGENT_CORS_ORIGINS` / `AGENT_API_TOKEN`。

## 目标

- `npm run build` 产出静态文件，理解它与 dev server 的区别；
- 选对部署拓扑：同源反向代理优先，跨源时正确配 CORS 白名单；
- 部署后流式不被缓冲、Token 不进前端包、刷新不 404。

## 必要概念

### 构建产物是纯静态文件

`npm run build` 把 TSX 编译打包到 `dist/`（`index.html` + 带哈希的 JS/CSS），不再需要 Node 运行时，任何静态服务器都能托管。`npm run preview` 本地预览产物验证一遍再上线。注意构建期变量 `VITE_API_BASE` 是**打包时**写死的，换环境要重新构建；运行时改服务器环境变量对已打包的前端无效。

### 三种拓扑，优先同源

1. **同源反向代理（推荐）**：一个域名下，`/` 给静态文件、`/api/` 转发到后端 8000（去掉前缀，与开发期 Vite 代理同理）。浏览器全程同源，无 CORS；后端继续只绑回环或内网，不直接暴露。
2. **跨源直连**：前端在 `https://app.example.com`、API 在另一域名，前端构建时设 `VITE_API_BASE=https://api.example.com`，后端设 `AGENT_CORS_ORIGINS=https://app.example.com`（精确 Origin、逗号分隔、至多 32 个，`*` 被拒绝，见 `app/core/cors.py`）。本项目 CORS 允许的方法与头正好覆盖前端所需（`Authorization`、`Content-Type`、`X-Request-ID`）。
3. **后端顺带托管静态文件**：FastAPI 挂 `StaticFiles` 也能做，但那是改后端代码的事，不在本阶段范围；且与 API 路由同进程时要小心路径冲突。默认选 1。

本项目 `compose.yaml` 只把后端绑在 `127.0.0.1:8000`，说明它的定位是「本机/内网服务 + 前面有代理」。把前端与代理加进同一台机器时，代理把 `/api/` 转到 `127.0.0.1:8000` 即可，后端端口不要改成对公网开放。

### 流式部署的两个开关

SSE 经反向代理时必须关响应缓冲，否则帧被攒齐才下发、流式变整段（后端已带 `Cache-Control: no-cache` 与 `X-Accel-Buffering: no`，代理侧仍要配合，如 Nginx `proxy_buffering off;` 并拉长 `proxy_read_timeout`）。另外静态托管要配 SPA 回退：未知路径返回 `index.html`，否则刷新子路由 404；但 `/api/` 前缀不能被回退吞掉。

### Token 的正确位置

`AGENT_API_TOKEN` 是共享密钥：进了前端包就等于公开，任何人打开 JS 都能拿它调你的 API。部署形态决定它放哪：

- 个人自用、同源代理：由代理在转发 `/api/` 时注入 `Authorization` 头，浏览器永远见不到 Token；代理本身用自己的访问控制（如内网、Basic Auth、VPN）把门。
- 多人使用：单 Token 本就不是多用户身份系统（`app/core/auth.py` 明说），要么不上公网，要么先做真正的登录体系（阶段 2 的 JWT 任务），前端只存用户自己的凭证。
- 本地开发：默认不设 Token，零配置流程不变。

## 动手任务

把 05 节界面构建并以同源方式跑起来（本地模拟生产）：

1. 构建：`npm run build`，确认 `dist/` 产出；`npm run preview` 打开预览，页面能加载（此时 `/api` 代理不在 preview 里，接口失败属预期，下一步解决）。
2. 同源托管：用一个静态服务器 + 反向代理同时服务 `dist/` 与 `/api/` → `127.0.0.1:8000`（示例用 Nginx 配置片段，见下；本地可用任意等价工具验证思路）。后端保持 `.venv/bin/python -m uvicorn app:app` 或 Compose 启动。
3. 验证全链路：打开托管地址，会话列表、流式发送、工具卡、审批确认都正常；发 `calc 12*8+5` 时回答逐段出现（证明代理没缓冲）。
4. 跨源对照（可选）：把前端单独托管到另一端口、构建时设 `VITE_API_BASE` 直连后端，不配白名单时复现 CORS 报错，再给后端设 `AGENT_CORS_ORIGINS` 为前端精确 Origin 重启验证恢复。
5. 安全自检：在 `dist/` 产物里搜索 `AGENT_API_TOKEN` 的值与模型 Key，确认不存在；确认后端 8000 未对公网开放（只绑回环/内网）。

## 代码示例

同源反向代理（Nginx 片段，`/api/` 去前缀转发、关缓冲保流式、SPA 回退不吞 API）：

```nginx
server {
    listen 80;
    root /srv/agent-web/dist;

    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_buffering off;          # SSE 逐帧下发，不攒包
        proxy_read_timeout 300s;      # 长轮次不被代理掐断
        # 个人自用时由代理注入，浏览器见不到 Token：
        # proxy_set_header Authorization "Bearer <AGENT_API_TOKEN 的值>";
    }

    location / {
        try_files $uri $uri/ /index.html;  # SPA 回退
    }
}
```

跨源方案的构建与后端配置（对照实验用）：

```bash
# 前端：基地址打包时写死，换环境重新构建
VITE_API_BASE=https://api.example.com npm run build

# 后端：精确 Origin 白名单，通配符会被拒绝
AGENT_CORS_ORIGINS=https://app.example.com .venv/bin/python -m uvicorn app:app
```

## 官方文档

- Vite：[生产构建](https://vite.dev/guide/build)、[静态部署](https://vite.dev/guide/static-deploy)、[环境变量与模式](https://vite.dev/guide/env-and-mode)
- React 中文：[从零开始搭建 React 应用](https://zh-hans.react.dev/learn/build-a-react-app-from-scratch)
- MDN：[CORS](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/CORS)

## 验收标准

- [ ] `dist/` 构建产物经同源托管打开，会话、流式、工具卡、审批全链路可用；
- [ ] 流式回答逐段出现而非整段到达（代理缓冲已关）；
- [ ] 刷新任意前端路径不 404，`/api/` 请求不被 SPA 回退吞掉；
- [ ] 产物中搜不到 Token/模型 Key，后端端口未直接暴露公网；
- [ ] 能说清同源代理与跨源白名单两种拓扑各自要配什么、Token 分别放哪。

## 常见坑

- **preview 里接口全挂就以为构建坏了**：`vite preview` 默认不带 dev 代理，生产靠反向代理或 `VITE_API_BASE`，先分清环境。
- **改了服务器环境变量指望前端生效**：`VITE_` 变量打包时写死，换 API 地址必须重新构建。
- **代理缓冲吃掉流式**：界面从逐段变整段，先查 `proxy_buffering` 与超时，再怀疑后端。
- **SPA 回退吞 API**：`try_files` 把 `/api/...` 也回退成 `index.html`，接口返回 HTML 还报 JSON 解析错；API 前缀要单独 `location`。
- **为了省事把 Token 打进前端或后端端口开公网**：两者都等于把共享密钥/服务直接交出去；同源代理注入 + 回环绑定才是本项目的预期形态。
