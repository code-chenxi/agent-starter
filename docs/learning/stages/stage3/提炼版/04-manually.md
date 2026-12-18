# 手动部署（清单 阶段3 04-manually）

官方链接：https://fastapi.tiangolo.com/deployment/manually/

## 一句话

**手动部署 = 自己在一台服务器上装环境、起进程、配守护与反向代理**，最费劲但最能看清部署的每一层。

## 要点

- **标准四件套**：系统包/Python 环境 → 代码与依赖 → systemd 守护 Uvicorn → Nginx/Caddy 反向代理 + HTTPS。
- **进程必须被守护**：用 systemd unit 管理，崩溃自动重启、开机自启，日志进 journald。
- **应用只绑本机端口**：Uvicorn 听 `127.0.0.1:8000`，公网只暴露代理的 80/443，攻击面最小。
- **专用低权限用户跑应用**，不要用 root 直接跑 Web 服务。
- **更新流程固定**：拉代码 → 装依赖 → 跑测试/迁移 → 重启服务 → 看日志确认。

## 项目对照

- 本仓库 starter 手动部署就是把 `app.py` 放到服务器，systemd 里写 `uvicorn app:app` 启动命令。
- 以后车联网项目若自建 MQTT + FastAPI，手动部署/云服务器是绕不开的路线。
- 练一次手动部署，再用托管平台/Docker 时才知道它们替你省了什么。

## 常见误解

- 以为 SSH 上去 `nohup uvicorn ... &` 就算部署——**机器重启、进程崩溃、日志轮转全没人管**。
- 以为端口直接暴露 8000 给公网没问题——少了代理层就没有 HTTPS 与统一入口。

## 自测题

1. 手动部署的标准四件套是什么？
2. 为什么用 systemd 守护而不是 nohup？
3. 为什么应用只绑 127.0.0.1？

<details>
<summary>折叠答案</summary>

1. 运行环境、代码与依赖、systemd 守护进程、反向代理+HTTPS。
2. systemd 提供崩溃自动重启、开机自启、统一日志与状态管理。
3. 公网只暴露代理的 80/443，应用端口不直接对外，缩小攻击面。

</details>

## 示例

运行 `examples/stage3/04_manually.py`：本地模拟生成 systemd unit 与部署步骤清单并校验关键字段，不连接任何服务器。
