# Docker 基础（清单 阶段4 05-docker）

> 说明：当前虚拟机无 Docker（容器运行被内核限制挡住），本节命令为学习清单，示例只模拟生成配置；实操请在本地电脑上进行。阶段3 08-docker 讲 FastAPI 部署，本节补通用基础。

## 1. 容器解决什么问题

「在我机器上能跑」是软件协作的经典事故：Python 版本不同、系统库缺失、依赖版本漂移。Docker 把应用连同运行环境打成镜像，任何装了 Docker 的机器拉下来就能一致运行。它解决的是**环境一致性与隔离**，不是性能问题。

## 2. 核心概念

| 概念 | 类比 | 说明 |
|---|---|---|
| Dockerfile | 菜谱 | 构建镜像的指令清单 |
| 镜像 Image | 冷冻半成品 | 只读模板，分层存储 |
| 容器 Container | 做好的菜 | 镜像运行起来的实例，有自己的文件系统与网络 |
| Volume | 外接硬盘 | 持久化数据，独立于容器生命周期 |
| Registry | 镜像仓库 | Docker Hub 等，分发镜像 |

镜像分层：每条 Dockerfile 指令生成一层，层可缓存复用。这就是「先装依赖后拷代码」构建快的原因（阶段3 08 已讲）。

## 3. 容器与虚拟机

虚拟机虚拟整套硬件、跑独立操作系统，隔离强但重（GB 级、分钟启动）。容器共享宿主机内核，只隔离进程、文件系统、网络命名空间，轻（MB 级、秒启动）。代价：容器逃逸风险高于虚拟机，跑不可信代码要额外加固；且 Linux 容器依赖 Linux 内核，Windows/macOS 上 Docker 实际跑在轻量虚拟机里。

## 4. 常用命令清单

```bash
# 镜像
docker build -t myapp:0.1.0 .        # 按 Dockerfile 构建
docker images                        # 列出本地镜像
docker pull python:3.12-slim         # 拉取镜像
docker rmi myapp:0.1.0               # 删除镜像

# 容器
docker run -d --name myapp -p 8000:8000 myapp:0.1.0
docker ps                            # 运行中的容器
docker logs -f myapp                 # 跟踪日志
docker exec -it myapp bash           # 进入容器排查
docker stop myapp && docker rm myapp # 停止并删除

# 清理
docker system df                     # 看磁盘占用
docker image prune                   # 清无用镜像
```

`run` 常用参数：`-d` 后台、`-p` 端口映射、`-e` 环境变量、`-v` 挂载 volume、`--restart unless-stopped` 自动重启、`--rm` 退出即删（一次性任务）。

## 5. 网络与端口

每个容器有独立网络命名空间。`-p 8000:8000` 把宿主机 8000 转发到容器 8000；容器内服务必须绑 `0.0.0.0`，绑 `127.0.0.1` 时转发进不来。compose 里同一网络的服务可用服务名互访（如 `db:5432`），不用写 IP。

## 6. 数据持久化

容器可写层随容器删除而消失。需要保留的数据：

```bash
docker run -v mydata:/app/data myapp:0.1.0      # 命名 volume，Docker 管理
docker run -v /host/path:/app/data myapp:0.1.0  # 绑定挂载宿主机目录
```

数据库、上传文件、SQLite 库文件都必须落在 volume 上。开发时绑定挂载源码目录可实现改代码即时生效（配合热重载），生产则把代码打进镜像。

## 7. docker compose：多服务编排

```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
    depends_on: [db]
  db:
    image: postgres:16
    volumes: ["pgdata:/var/lib/postgresql/data"]
volumes:
  pgdata:
```

`docker compose up -d` 一键起全部服务，`docker compose down` 停掉（加 `-v` 连 volume 一起删，慎用）。本地联调依赖服务（数据库、Redis、MQTT broker）是 compose 的主场：起停干净，不污染宿主机环境。

## 8. 与本项目的关系

starter：本地用 compose 起依赖、应用容器化部署（阶段3 08）。车联网项目：MQTT broker（EMQX/Mosquitto）用容器本地联调，T-Box 模拟器与 FastAPI 各一个服务，compose 一份文件拉起全套。掌握 Docker 基础后，云容器平台（阶段3 06）只是把 compose 的思想搬到云上。

## 常见坑

- **数据没挂 volume**：删容器数据全丢，数据库尤其致命。
- **容器内绑 127.0.0.1**：端口映射不通，排查半天。
- **镜像 tag 用 latest**：不可复现、无法回滚。
- **密钥打进镜像**：镜像分发即泄露，运行时注入。
- **磁盘被镜像/日志打满**：定期 prune，日志配轮转。
- **compose down -v 误删数据卷**：`-v` 是删数据的，生产慎用。
- **在容器里改代码当修复**：重建即消失，改动必须回 Dockerfile/源码。

## 本章自检

- [ ] 能说清 Dockerfile、镜像、容器、volume、registry 五概念；
- [ ] 能解释容器与虚拟机的区别；
- [ ] 熟悉 build/run/ps/logs/exec/stop/rm 命令；
- [ ] 知道端口映射与 0.0.0.0 的关系；
- [ ] 能写多服务 compose 并说明 volume 用途。
