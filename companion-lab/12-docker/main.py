# 运行：python companion-lab/12-docker/main.py
"""配套知识 05-docker：本地模拟命令清单与 compose 校验，未真运行 Docker。

当前虚拟机无 Docker，本示例只组装命令文本并校验 compose 结构。
"""

COMMANDS = [
    ("构建镜像", "docker build -t agent-starter:0.1.0 ."),
    ("后台运行", "docker run -d --name agent-starter -p 8000:8000 agent-starter:0.1.0"),
    ("看日志", "docker logs -f agent-starter"),
    ("进入容器", "docker exec -it agent-starter bash"),
    ("停止删除", "docker stop agent-starter && docker rm agent-starter"),
    ("编排启动", "docker compose up -d"),
]

COMPOSE = """services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
    volumes: ["appdata:/app/data"]
    restart: unless-stopped
volumes:
  appdata:
"""


def main() -> None:
    print("== 常用命令（模拟，未真运行：虚拟机无 Docker）==")
    for desc, cmd in COMMANDS:
        print(f"{desc}: {cmd}")
    print("\n== compose 配置 ==")
    print(COMPOSE)

    assert "docker build" in COMMANDS[0][1]
    assert "-p 8000:8000" in COMMANDS[1][1]
    for key in ["services:", "volumes:", "appdata", "${LLM_API_KEY}"]:
        assert key in COMPOSE, f"compose 缺少 {key}"
    print("断言通过：命令与 compose 结构正确（未构建/未运行容器）")


if __name__ == "__main__":
    main()
