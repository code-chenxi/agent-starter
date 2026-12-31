# 第 11 周：Docker 部署

参考：配套代码 `weekly-lab/week11/main.py`；项目代码在仓库根目录的 `Dockerfile`、`compose.yaml`、`.dockerignore`，部署校验与冒烟探针在 `app/deployment/`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：代码、配置与离线验证已完成。** 当前执行环境没有 Docker CLI 与守护进程，所以没能在这里实际构建镜像、重启容器。

## 本节目标

- 给出一套可重复的容器部署：同样的输入，每次构建出同样的镜像；
- SQLite 数据持久化，容器重启、重建都不丢；
- 带健康检查，部署后能自动确认服务真的活着；
- 本地暴露方式安全，不把未鉴权的 Agent 接口意外放到公网；
- 验证命令可复用，换台机器照着跑就能确认部署无误。

## 概念讲解

### 镜像：只装运行需要的东西，非 root 运行

`Dockerfile` 以 `python:3.12-slim-bookworm` 为基础镜像，按 `pyproject.toml` 安装本地项目与运行时依赖，只拷贝应用与默认知识库，然后切换到系统用户 `app` 运行。字节码与 pip 缓存被禁用，`/data` 目录归运行时用户所有，`HEALTHCHECK` 用标准库调用 `/health`，不用为了探活额外装 `curl`。

配套代码 `weekly-lab/week11/main.py` 用纯标准库拼一份最小 `Dockerfile` 并自检关键项：非 root 用户、暴露端口、启动命令一个不能少。记住这三项的顺序也有讲究——先装依赖、拷代码，最后才 `USER app` 降权，构建阶段需要写权限的步骤别放到降权之后。

`.dockerignore` 排除 Git 元数据、本地虚拟环境、缓存、数据库文件、测试、文档、示例、各种 `.env` 变体与快照同步文件。这样构建上下文里根本不包含本地凭据与状态——防泄露的第一道关是「不让它进构建上下文」，而不是「进了再小心」。凭据永远不嵌进镜像或 Compose 文件。

### Compose：持久化、加固、只绑本地

`compose.yaml` 把命名卷 `agent-data` 挂到 `/data`，并设置 `AGENT_DATABASE_PATH=/data/agent.db`，数据因此活在容器生命周期之外。根文件系统只读运行，另给一个可写的 `/tmp` tmpfs；丢弃全部 Linux capabilities，开启 `no-new-privileges`；8000 端口只绑 `127.0.0.1`。

只绑本地是刻意的：这个 Agent 接口没有鉴权，绑到 `0.0.0.0` 就等于把未鉴权接口暴露给整个网络。本地部署先把暴露面收到最小，公网部署是另一套设计（见本节末尾的限制）。

模型设置与可靠性参数用 `${...}` 引用，从操作者的进程环境解析，文件里不存任何凭据字面量。配置走环境变量、密钥不进仓库，这条和第 10 周「追踪不记密钥」是同一个原则在部署层的延伸。

### 验证工具：先查文件，再探活服务

`app.deployment` 提供两档验证。第一档只查文件，不需要服务在跑：

```bash
.venv/bin/python -m app.deployment --files-only --root .
```

它核对：基础镜像、最终用户非 root、健康检查、无凭据字面量、只绑本地、命名卷、只读根文件系统、权限加固、运行时环境引用、敏感文件排除在构建上下文之外。

部署跑起来之后用第二档冒烟探针：

```bash
.venv/bin/python -m app.deployment \
  --base-url http://127.0.0.1:8000
```

探针先查 `/health`，再用 `calc 6*7` 调 `/agent` 并要求结果为 `42`——只查健康接口不够，要证明业务路径也通。报告只给 HTTP 状态与失败分类，永不回显原始响应体或凭据。

### 当前限制

- 本里程碑的执行环境不提供 `docker` 与 Docker 守护进程，所以没有构建镜像、没有启动容器，真实的重启与卷持久化测试还欠着，要在有 Docker 的机器上补；
- 镜像用 `pyproject.toml` 里的普通版本范围，而不是完全锁定的 wheel 集合。正式发布应加锁文件，并在 CI 里核对镜像摘要；
- Compose 刻意只绑本地且不加鉴权。公网部署需要带鉴权的反向代理、TLS、限流与独立的密钥管理设计。

## 动手练习

1. 跑配套示例，看最小 `Dockerfile` 的拼装与关键项自检：

   ```bash
   python weekly-lab/week11/main.py
   ```

   预期输出断言通过一行。删掉示例里的 `USER app` 再跑，确认自检能报出缺失项——验证工具的价值在于能抓住错误，而不只是对正确的点头。

2. 项目任务要点（对应下方本周任务）：写瘦身、非 root 的生产 `Dockerfile` 与敏感文件忽略策略；写只绑本地、带命名卷与加固设置的 Compose 服务；加正式的部署文件校验与 HTTP 冒烟探针；用确定性测试覆盖部署安全不变量与探针行为；最后把部署、持久化、验证、安全边界与「无守护进程」的限制写成文档。

## 常见坑

- **密钥进镜像**：构建时把密钥拷进去或写进 `Dockerfile`，镜像一旦分发密钥就跟着走。密钥只从运行环境注入。
- **以 root 运行**：容器被攻破就是 root 权限。构建完立刻切到普通用户，数据目录提前改好属主。
- **数据写在容器层**：SQLite 放在容器可写层，容器一删数据全没。必须挂命名卷，并让应用路径指向卷内。
- **端口绑 `0.0.0.0`**：未鉴权接口直接暴露到局域网甚至公网。本地部署只绑 `127.0.0.1`。
- **只查健康接口就宣布部署成功**：进程活着不等于业务通。冒烟要走一遍真实请求并核对结果。
- **`.dockerignore` 漏项**：`.env`、数据库、虚拟环境进了构建上下文，既拖慢构建又可能把本地状态与凭据带进镜像。

## 本周任务

- [x] W11-T01（[Issue #157](https://github.com/code-chenxi/agent-starter/issues/157) /
  [PR #162](https://github.com/code-chenxi/agent-starter/pull/162)）加入瘦身、非 root 的
  生产 `Dockerfile` 与敏感文件构建忽略策略。
- [x] W11-T02（[Issue #158](https://github.com/code-chenxi/agent-starter/issues/158) /
  [PR #163](https://github.com/code-chenxi/agent-starter/pull/163)）加入只绑本地的
  Compose 服务，带命名 SQLite 卷与加固的运行时设置。
- [x] W11-T03（[Issue #159](https://github.com/code-chenxi/agent-starter/issues/159) /
  [PR #164](https://github.com/code-chenxi/agent-starter/pull/164)）加入正式的部署文件
  校验与 HTTP 冒烟探针。
- [x] W11-T04（[Issue #160](https://github.com/code-chenxi/agent-starter/issues/160) /
  [PR #165](https://github.com/code-chenxi/agent-starter/pull/165)）用确定性测试覆盖
  部署安全不变量与冒烟行为。
- [x] W11-T05（[Issue #161](https://github.com/code-chenxi/agent-starter/issues/161) /
  [PR #166](https://github.com/code-chenxi/agent-starter/pull/166)）
  记录部署、持久化、验证、安全边界与无 Docker 守护进程的限制。

## 验收清单

- [x] Docker 镜像定义可由项目元数据复现，并以非 root 用户运行。
- [x] 凭据永不嵌进镜像或 Compose 文件。
- [x] SQLite 存放在 `/data` 的命名卷上。
- [x] 容器与 Compose 配置都定义了健康检查。
- [x] 发布端口绑 `127.0.0.1`，避免把未鉴权的 Agent 接口意外暴露到公网。
- [ ] 在装有 Docker 的机器上实际验证镜像构建与容器重启。

## 运行与验证

在装有 Docker Engine 与 Compose 插件的机器上：

```bash
docker compose build
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8000/health
```

使用真实服务商时，先在操作者 shell 里导出配置，再重建服务：

```bash
export AGENT_MODEL_MODE=real
export AGENT_MODEL_API_KEY="<your-key>"
docker compose up -d --force-recreate
```

不要把密钥写进 `Dockerfile`、`compose.yaml` 或提交进仓库的环境文件。

验证持久化：

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'

docker compose restart agent
curl -s http://127.0.0.1:8000/tasks/<task_id>
```

任务重启后仍在，因为 SQLite 位于命名卷 `agent-data` 里。用 `docker compose down` 移除服务但不删数据；只有确实想删数据库时才加 `--volumes`。

离线验证：

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m app.deployment --files-only --root .
```

2026-12-19 的验证结果：

- `234 passed`，完全离线；
- 只查文件的校验：11 项检查全部通过；
- Python 单元测试覆盖冒烟探针成功与失败的模拟传输、CLI 退出码、不安全的仓库夹具与响应体脱敏。

## 小结

部署的要点是把「能跑」变成「可重复地、安全地跑」：镜像只装运行时需要的东西并以非 root 运行，凭据不进构建上下文也不进镜像，数据放命名卷，端口只绑本地，根文件系统只读、权限收到最小。验证分两档——先静态查文件，再对活服务做业务冒烟。本周欠的一笔账也写明了：真实构建与重启还没在有 Docker 的机器上跑过，验收清单里那一项保持未勾。
