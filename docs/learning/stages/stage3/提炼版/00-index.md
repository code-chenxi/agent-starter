# 部署总览（清单 阶段3 00-index）

官方链接：https://fastapi.tiangolo.com/deployment/index/

## 一句话

**部署 = 把本地能跑的 FastAPI 应用，变成别人能通过网络稳定访问的服务**，核心是选对运行方式并管好进程、端口、HTTPS 与配置。

## 要点

- **本地开发用 `fastapi dev`（热重载），生产用 `fastapi run` 或直接 `uvicorn`**，不要把带 reload 的开发服务器暴露到公网。
- **ASGI 服务器（Uvicorn）负责监听端口、接收 HTTP、调用你的 app**；FastAPI 本身不监听网络，类比 Spring Boot 内嵌 Tomcat 的那一层。
- **部署路径分三类**：托管平台（如 FastAPI Cloud）、云服务器手动部署、Docker 容器部署；本阶段后几节逐个展开。
- **生产环境必须关掉 debug、限制 CORS、密钥走环境变量**，不要把 `.env` 提交进仓库。
- **先想清楚四件事再选方案**：流量多大、要不要 HTTPS 域名、能不能接受冷启动、预算多少。
- **健康检查接口（如 `/health`）是部署标配**，平台靠它判断服务是否存活。

## 项目对照

- 本仓库 `app.py` 本地用 uvicorn 跑；部署时入口不变，变的是启动命令、host/port 与环境变量。
- 第 2 周接 LLM 后，API Key 只能放部署环境的环境变量里，绝不能写进代码或镜像。
- 12 周计划后期（部署周）会真正把这个 starter 上线，本节先建立全局地图。

## 常见误解

- 以为部署就是把代码传到服务器——**进程守护、重启策略、日志、HTTPS 才是部署的大头**。
- 以为 `--reload` 能上生产——它会多占资源且行为不可控。

## 自测题

1. FastAPI 和 Uvicorn 各负责什么？
2. 为什么生产不能用 `fastapi dev`？
3. 部署前要先想清楚哪四件事？

<details>
<summary>折叠答案</summary>

1. FastAPI 处理路由与业务逻辑；Uvicorn 是 ASGI 服务器，监听端口、解析 HTTP、调用 app。
2. dev 模式带热重载与调试行为，资源占用高、稳定性差，且可能暴露调试信息。
3. 流量规模、HTTPS/域名需求、冷启动容忍度、预算。

</details>

## 示例

运行 `examples/stage3/00_index.py`：本地模拟打印开发与生产两套启动命令及部署前检查清单，不真正启动服务器。
