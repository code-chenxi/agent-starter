# Docker 部署（清单 阶段3 08-docker）

官方链接：https://fastapi.tiangolo.com/deployment/docker/

> 说明：当前虚拟机无 Docker（容器运行被内核限制挡住），本节示例只生成/校验配置文本，未真正构建镜像；实操请在本地电脑或云服务器上进行。

## 1. Docker 解决什么问题

手动部署的痛点是环境复现：Python 版本、系统库、依赖版本，服务器上逐项对齐。Docker 把这些全部打进镜像：

```text
Dockerfile（配方）──build──▶ 镜像（成品模板）──run──▶ 容器（运行实例）
```

镜像在任何装了 Docker 的机器上行为一致。部署从「在服务器上装环境」变成「把镜像拉过去运行」，回滚就是换回旧 tag 的镜像。

## 2. FastAPI 应用的 Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 先装依赖（利用层缓存）
COPY pyproject.toml ./
RUN pip install --no-cache-dir fastapi uvicorn

# 再拷代码
COPY app.py ./

# 非 root 运行
RUN useradd -m appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

关键点逐条对应前面几节：基础镜像固定小版本（01）、绑 `0.0.0.0`（00）、单 Worker 靠加副本扩容（07）、密钥不进镜像运行时注入（06）。

## 3. 构建与运行

```bash
docker build -t agent-starter:0.1.0 .
docker run -d --name agent-starter \
  -p 8000:8000 \
  -e LLM_API_KEY=... \
  --restart unless-stopped \
  agent-starter:0.1.0
docker logs -f agent-starter
curl http://127.0.0.1:8000/health
```

- `-p 宿主机端口:容器端口` 做端口映射；
- `-e` 注入环境变量（生产用密钥服务或 env 文件，别把真值写进脚本提交）；
- `--restart` 让容器崩溃/机器重启后自动恢复，相当于手动部署的 systemd 守护。

## 4. .dockerignore 与镜像瘦身

建 `.dockerignore` 排除 `.git`、`.venv`、`__pycache__`、`.env` 等：构建上下文小、速度快，也防止密钥被误拷进镜像。用 slim 基础镜像、pip 加 `--no-cache-dir`、多阶段构建，都是常见瘦身手段。

## 5. 数据持久化

容器文件系统是临时的：容器删掉，里面写的数据全没。需要持久的数据：

- 数据库放外部（托管数据库或独立容器+volume）；
- 上传文件放对象存储或挂载 volume；
- 日志打标准输出，由 Docker/平台收集，不要只写容器内文件。

## 6. 多服务编排（compose 概念）

服务变多后用 docker compose 一份文件声明全部服务、网络与 volume：

```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    environment:
      - LLM_API_KEY=${LLM_API_KEY}
    restart: unless-stopped
```

车联网项目未来的 MQTT broker + FastAPI + Agent 就适合这样编排。生产大规模场景再上 Kubernetes，概念仍是镜像+副本+负载均衡。

## 常见坑

- **密钥进镜像**：`COPY .env` 或写死在 Dockerfile，镜像一分发全泄露。
- **绑 127.0.0.1**：容器外访问不到，必须 `0.0.0.0`。
- **用 latest 当版本**：无法回滚、不可复现，tag 要对应代码版本。
- **root 运行**：容器逃逸风险放大，用非 root 用户。
- **数据写容器内**：重建容器数据全丢，持久化走 volume/外部存储。
- **改一行代码全量重装依赖**：Dockerfile 顺序写反，层缓存失效，构建慢到怀疑人生。

## 本章自检

- [ ] 能说清 Dockerfile、镜像、容器三者关系；
- [ ] 能写出 FastAPI 应用的 Dockerfile 并解释每行；
- [ ] 知道端口映射、环境变量注入、restart 策略的用法；
- [ ] 能说清容器数据为什么不持久、怎么办。
