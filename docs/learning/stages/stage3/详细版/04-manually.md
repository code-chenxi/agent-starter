# 手动部署（清单 阶段3 04-manually）

官方链接：https://fastapi.tiangolo.com/deployment/manually/

## 1. 手动部署的全景

一台空白云服务器到能对外服务，要依次完成：

```text
系统初始化（用户/防火墙/更新）
→ 装 Python 与依赖工具
→ 拉代码、建虚拟环境、装依赖
→ 写 systemd unit 守护 Uvicorn
→ 配 Nginx/Caddy 反向代理 + HTTPS
→ 域名解析指向服务器
→ 验证健康检查与日志
```

每一步都不难，难在**顺序与细节**：权限、路径、环境变量、防火墙端口，错一处就是 502 或起不来。

## 2. 环境与代码

```bash
sudo apt update && sudo apt install -y python3.12 python3.12-venv git
sudo useradd -m -s /bin/bash appuser
sudo -u appuser git clone <仓库地址> /home/appuser/agent-starter
cd /home/appuser/agent-starter
python3.12 -m venv .venv
.venv/bin/pip install -e .   # 或按锁定文件安装
```

要点：专用用户跑应用、虚拟环境隔离依赖、版本按锁定文件装（见 01-versions）。

## 3. systemd 守护进程

`/etc/systemd/system/agent-starter.service`：

```ini
[Unit]
Description=Agent Starter FastAPI
After=network.target

[Service]
User=appuser
WorkingDirectory=/home/appuser/agent-starter
EnvironmentFile=/home/appuser/agent-starter/.env
ExecStart=/home/appuser/agent-starter/.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now agent-starter
systemctl status agent-starter
journalctl -u agent-starter -f   # 看日志
```

`Restart=always` + `enable` 解决崩溃重启与开机自启；`EnvironmentFile` 把密钥放在服务器本地文件（权限 600），不进仓库。

## 4. 反向代理与防火墙

Nginx/Caddy 监听 80/443 转发到 `127.0.0.1:8000`（配置见 03-https）。防火墙只放行 22（SSH，最好限源 IP）、80、443；8000 不对公网开放。

## 5. 日常更新流程

```bash
cd /home/appuser/agent-starter
git pull
.venv/bin/pip install -e .        # 依赖有变才需要
.venv/bin/python -m pytest -q     # 先测再重启
sudo systemctl restart agent-starter
curl -s http://127.0.0.1:8000/health
```

把这套写成脚本或至少记在运维笔记里，**不要靠记忆现敲**。更进一步可用 CI 在推送后自动执行，但原理就是这几步。

## 6. 排障顺序

服务打不开时按层查：`systemctl status` 看进程 → `journalctl` 看应用日志 → 本机 `curl 127.0.0.1:8000` 分清是应用还是代理问题 → 查代理日志 → 查防火墙/安全组 → 查域名解析。**先分层定位，再动手改**，不要一上来重装。

## 常见坑

- **用 root 跑应用**：漏洞被利用就是整机沦陷。
- **.env 权限过宽**：密钥文件应 600 且属主为应用用户。
- **改了 unit 没 daemon-reload**：systemd 还在用旧配置。
- **8000 端口暴露公网**：绕过代理与 HTTPS，等于开了后门。
- **更新不跑测试直接重启**：坏代码直接上线且无回滚记录。
- **日志只看终端**：手动 nohup 的输出没人收集，崩了无从查起。

## 本章自检

- [ ] 能按顺序说出手动部署的七个步骤；
- [ ] 能写出 systemd unit 的关键字段并解释 Restart/EnvironmentFile；
- [ ] 知道防火墙只放行哪些端口、为什么；
- [ ] 能按分层顺序排查服务打不开。
