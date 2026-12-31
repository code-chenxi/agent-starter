# 运行：python ai-lab/deploy/04-manually/main.py
"""部署 04-manually：本地模拟生成 systemd unit 与部署步骤，不连服务器。"""

UNIT_TEMPLATE = """[Unit]
Description=Agent Starter FastAPI
After=network.target

[Service]
User={user}
WorkingDirectory={workdir}
EnvironmentFile={workdir}/.env
ExecStart={workdir}/.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000 --proxy-headers
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

STEPS = [
    "系统初始化：建专用用户、配防火墙（只放行 22/80/443）",
    "装 Python、拉代码、建 venv、按锁定装依赖",
    "写 systemd unit 并 daemon-reload + enable --now",
    "配 Caddy/Nginx 反向代理与 HTTPS",
    "域名解析指向服务器",
    "curl 健康检查 + journalctl 看日志确认",
]


def main() -> None:
    unit = UNIT_TEMPLATE.format(user="appuser", workdir="/home/appuser/agent-starter")
    print("== systemd unit（模拟生成）==")
    print(unit)
    print("== 部署步骤 ==")
    for i, step in enumerate(STEPS, 1):
        print(f"{i}. {step}")

    for key in ["Restart=always", "127.0.0.1", "EnvironmentFile", "WantedBy"]:
        assert key in unit, f"unit 缺少 {key}"
    assert "root" not in unit.split("User=")[1].splitlines()[0]
    print("\n断言通过：unit 关键字段齐全且非 root 运行（未连接任何服务器）")


if __name__ == "__main__":
    main()
