# 第 11 周：Docker 部署

参考：配套代码 `app-lab/06-logging-deploy/main.py`；项目代码在仓库根目录的 `Dockerfile`、`compose.yaml`、`.dockerignore`，部署校验与冒烟探针在 `app/deployment/`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：代码、配置与离线验证已完成。** 当前执行环境没有 Docker CLI 与守护进程，所以没能在这里实际构建镜像、重启容器。

## 本节目标

- 给出一套可重复的容器部署：同样的输入，每次构建出同样的镜像；
- SQLite 数据持久化，容器重启、重建都不丢；
- 带健康检查，部署后能自动确认服务真的活着；
- 本地暴露方式安全，不把未鉴权的 Agent 接口意外放到公网；
- 验证命令可复用，换台机器照着跑就能确认部署无误。

## 这周学什么

第 11 周把前面十周的服务装进容器，目标是路线图那句话：**让项目能在另一台机器上按文档启动**。知识点清单如下，每项都对应仓库里的真实文件：

| 知识点 | 要理解什么 | 项目落点 |
| --- | --- | --- |
| 镜像与容器 | 镜像是只读模板，容器是它的运行实例；重建容器不等于重建镜像 | `Dockerfile` 与 `compose.yaml` 的 `agent` 服务 |
| Dockerfile 分层 | 指令顺序影响缓存与权限；先装依赖拷代码、最后降权 | 根目录 `Dockerfile` |
| 构建上下文与 `.dockerignore` | 构建时哪些文件会被送进构建环境，敏感文件如何挡在门外 | `.dockerignore` |
| 环境变量配置 | 配置与密钥运行时注入，不写进镜像与仓库 | `compose.yaml` 的 `${...}` 引用，`app/core/config.py` 的 `Settings` |
| Volume 持久化 | 数据活在容器生命周期之外，删容器不删数据 | 命名卷 `agent-data` 挂到 `/data` |
| 端口映射与绑定地址 | `127.0.0.1:8000:8000` 与 `0.0.0.0` 暴露面的区别 | `compose.yaml` 的 `ports` |
| Docker Compose | 用一份声明文件描述服务、卷、健康检查与加固设置 | `compose.yaml` |
| 健康检查 | 存活探针查什么、多久查一次、失败几次算不健康 | `Dockerfile` 的 `HEALTHCHECK` 与 Compose 的 `healthcheck`，目标都是 `/health` |
| 部署后日志与冒烟 | 部署完如何确认「真的能用」而不只是「进程在跑」 | `app/deployment/checks.py` 的 `validate_deployment_files` 与 `smoke_deployment` |
| 权限加固 | 非 root、只读根文件系统、丢弃 capabilities、`no-new-privileges` | `Dockerfile` 的 `USER app`，`compose.yaml` 的 `read_only`/`cap_drop`/`security_opt` |

学习顺序建议：先跑配套示例看最小 `Dockerfile` 的关键项，再逐行读仓库的 `Dockerfile` 与 `compose.yaml`，然后读 `app/deployment/checks.py` 看这些不变量如何被自动校验，最后在有 Docker 的机器上按「运行与验证」实操一遍。本周还有一个隐藏知识点：**环境不具备时如何诚实交付**——代码与离线验证做完、真实构建没跑，就把未验项明写在验收清单里，而不是假装全绿。

## 概念讲解

### 镜像：只装运行需要的东西，非 root 运行

`Dockerfile` 以 `python:3.12-slim-bookworm` 为基础镜像，按 `pyproject.toml` 安装本地项目与运行时依赖，只拷贝应用与默认知识库，然后切换到系统用户 `app` 运行。字节码与 pip 缓存被禁用，`/data` 目录归运行时用户所有，`HEALTHCHECK` 用标准库调用 `/health`，不用为了探活额外装 `curl`。

配套代码 `app-lab/06-logging-deploy/main.py` 用纯标准库拼一份最小 `Dockerfile` 并自检关键项：非 root 用户、暴露端口、启动命令一个不能少。记住这三项的顺序也有讲究——先装依赖、拷代码，最后才 `USER app` 降权，构建阶段需要写权限的步骤别放到降权之后。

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

### 逐行读 `Dockerfile`

仓库根目录的 `Dockerfile` 不长，每一行都有理由：

- `FROM python:3.12-slim-bookworm`：选 slim 变体而不是完整镜像，少装用不到的系统包，攻击面与体积都小；版本写死大版本加发行版代号，构建可预期。
- `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ...`：不写字节码缓存（根文件系统只读时也不会试图写），日志不缓冲（容器日志能实时看到），pip 不查版本更新、不留缓存。
- `groupadd`/`useradd` 建系统用户 `app`：在拷代码之前先建好用户，后面改属主才有对象。
- 只拷三样：`pyproject.toml`、`app/`、`docs/knowledge/`。测试、文档、示例、本地数据一律不进镜像——镜像里有什么，拿到镜像的人就有什么。
- `pip install --no-cache-dir .` 按 `pyproject.toml` 装项目与运行时依赖；`install -d -o app -g app -m 0750 /data` 提前建好数据目录并给运行时用户属主，因为降权之后就没权限建了。
- `USER app` 之后才设 `AGENT_DATABASE_PATH=/data/agent.db` 与知识库路径，`EXPOSE 8000` 声明端口，`HEALTHCHECK` 每 15 秒用标准库 `urllib` 打 `/health`（超时 3 秒、启动宽限 10 秒、连续失败 3 次判不健康），不用为探活多装 `curl`。
- `CMD` 用 exec 形式（JSON 数组）启动 uvicorn，进程直接成为容器主进程，信号能正确传到应用，优雅关停才有机会执行；监听 `0.0.0.0:8000` 是容器内部地址，对外暴露范围由 Compose 的端口绑定决定，两者不要混淆。

### 逐项读 `compose.yaml`

Compose 文件把「怎么跑」写成声明：服务名 `agent`，镜像 `agent-starter:local` 从当前目录构建；端口 `"127.0.0.1:8000:8000"` 只绑本地回环；环境变量全部用 `${AGENT_...:-}` 从操作者进程环境透传，未设置时为空、由应用走默认值，文件里没有任何凭据字面量，只有 `AGENT_DATABASE_PATH` 与 `AGENT_KNOWLEDGE_DIR` 两个容器内路径写死——它们是部署结构，不是秘密。命名卷 `agent-data` 挂到 `/data`，SQLite 文件因此活在卷里：`docker compose down` 删服务不删卷，数据还在；只有显式 `--volumes` 才连数据一起删。加固三件套：`read_only: true` 让根文件系统只读，另给 64 MB 的 `/tmp` tmpfs 满足临时文件需求；`cap_drop: [ALL]` 丢弃全部 Linux capabilities；`security_opt: no-new-privileges:true` 禁止提权。`restart: unless-stopped` 让容器在宿主重启后自恢复，健康检查与镜像内定义一致。

这里有个值得学的对应关系：应用侧 `Settings` 的每个可配置项，Compose 里都有同名环境变量透传。第 9 周的 `AGENT_ORCHESTRATOR`、第 10 周的重试与超时参数，部署时都能不改镜像只改环境来调整——配置与代码分离，靠的就是这条透传链不断。

### 校验工具如何工作

`app/deployment/checks.py` 的 `validate_deployment_files` 做十一项静态检查，名字就说明了查什么：`dockerfile.base`（基础镜像显式）、`dockerfile.non_root`（最后一个 `USER` 不是 root）、`dockerfile.healthcheck`、`dockerfile.no_secret_literals`（`ENV`/`ARG` 里没有凭据字面量）、`compose.localhost_binding`、`compose.named_sqlite_volume`、`compose.read_only_root`、`compose.privilege_hardening`、`compose.healthcheck`、`compose.runtime_environment`（设置走运行时引用而非字面量）、`dockerignore.sensitive_build_context`。实现上它解析逻辑行、剥 YAML 注释、解析端口短语法——是认真的文本校验而不是关键词碰运气。`smoke_deployment` 则对活服务做两步探针：先 `GET /health` 并确认状态 ok 且工具列表含 `calculator`，再 `POST /agent` 用 `calc 6*7` 要求结果 42；响应体有大小上限、非 200 不读正文、报告只给状态与失败分类，永不回显原始响应或凭据。`app/deployment/__main__.py` 把两者接成 CLI：`--files-only` 查文件，`--base-url` 探活，退出码 0/1 表示通过与否，可以直接进 CI。

为什么要把部署不变量写成代码校验？因为 `Dockerfile` 与 `compose.yaml` 是最容易在「顺手改一下」时被改坏的文件：有人为了调试把端口改成 `0.0.0.0`、把密钥写进 `ENV`、把 `USER` 删掉，代码评审未必看得出来，校验脚本每次都看得出来。这和第 10 周把不变量放进 `ToolSpec.__post_init__` 是同一个思路：**能自动检查的约定，就不要靠人记**。

### 存活与就绪：健康检查查哪一个

项目有两个探针：`/health` 是存活（liveness），只证明进程在跑、路由通，不查依赖，且永远公开，容器健康检查用它；`/ready` 是就绪（readiness），查数据库可写、模型配置与知识库状态，依赖坏了返回 503。分开的理由是：依赖暂时坏掉时应该停止接流量（就绪失败），而不是让编排器把容器反复重启（存活失败）——重启解决不了数据库的问题，只会制造重启循环。配套示例的 `readiness` 函数讲的正是就绪语义。部署时若把健康检查指向 `/ready`，知识库一出问题容器就被判不健康并重启，反而更难恢复。

### 当前限制

- 本里程碑的执行环境不提供 `docker` 与 Docker 守护进程，所以没有构建镜像、没有启动容器，真实的重启与卷持久化测试还欠着，要在有 Docker 的机器上补；
- 镜像用 `pyproject.toml` 里的普通版本范围，而不是完全锁定的 wheel 集合。正式发布应加锁文件，并在 CI 里核对镜像摘要；
- Compose 刻意只绑本地且不加鉴权。公网部署需要带鉴权的反向代理、TLS、限流与独立的密钥管理设计。

## 动手练习

1. 跑配套示例，看最小 `Dockerfile` 的拼装与关键项自检：

   ```bash
   python app-lab/06-logging-deploy/main.py
   ```

   预期输出断言通过一行。删掉示例里的 `USER app` 再跑，确认自检能报出缺失项——验证工具的价值在于能抓住错误，而不只是对正确的点头。

2. 项目任务要点（对应下方本周任务）：写瘦身、非 root 的生产 `Dockerfile` 与敏感文件忽略策略；写只绑本地、带命名卷与加固设置的 Compose 服务；加正式的部署文件校验与 HTTP 冒烟探针；用确定性测试覆盖部署安全不变量与探针行为；最后把部署、持久化、验证、安全边界与「无守护进程」的限制写成文档。

3. 逐行标注（约 20 分钟）：打开 `Dockerfile` 与 `compose.yaml`，给每一行写一句「删掉它会怎样」。重点想三处：`USER app` 挪到 `pip install` 之前会怎样；`AGENT_DATABASE_PATH` 若指向 `/app/data/agent.db` 会怎样（提示：根文件系统只读且不在卷上）；端口改成 `"8000:8000"` 暴露面变成什么样。

4. 让校验工具抓错：在临时副本里分别制造四种错误——删掉 `USER app`、把端口改成 `0.0.0.0` 绑定、在 `Dockerfile` 里加一行带密钥字面量的 `ENV`、从 `.dockerignore` 删掉 `.env`——每次跑 `python -m app.deployment --files-only --root <副本目录>`，确认对应检查项变红、退出码为 1。不要改仓库原件，用副本练。

5. 有 Docker 时的完整实操：按「运行与验证」构建、启动、查健康、发一次 Agent 任务、重启容器、再查任务是否还在；然后 `docker compose down` 后重新 `up`，确认数据仍在；最后理解 `--volumes` 删的是什么。把每一步的实际输出与预期对照，任何一步对不上先看 `docker compose logs` 与 `docker compose ps` 的健康状态。

6. 冒烟探针练习：服务跑起来后跑 `python -m app.deployment --base-url http://127.0.0.1:8000`，确认两项检查通过；再把 `--base-url` 指向一个错误端口，观察失败报告长什么样——注意它只给分类不回显响应体。思考：为什么只查 `/health` 不够、必须再走一遍 `calc 6*7`？

## 常见坑

- **密钥进镜像**：构建时把密钥拷进去或写进 `Dockerfile`，镜像一旦分发密钥就跟着走。密钥只从运行环境注入。
- **以 root 运行**：容器被攻破就是 root 权限。构建完立刻切到普通用户，数据目录提前改好属主。
- **数据写在容器层**：SQLite 放在容器可写层，容器一删数据全没。必须挂命名卷，并让应用路径指向卷内。
- **端口绑 `0.0.0.0`**：未鉴权接口直接暴露到局域网甚至公网。本地部署只绑 `127.0.0.1`。
- **只查健康接口就宣布部署成功**：进程活着不等于业务通。冒烟要走一遍真实请求并核对结果。
- **`.dockerignore` 漏项**：`.env`、数据库、虚拟环境进了构建上下文，既拖慢构建又可能把本地状态与凭据带进镜像。

- **构建缓存掩盖问题**：本地构建成功可能只是命中了旧层缓存。换机器或 CI 上冷构建才暴露缺文件、缺依赖；验证部署要在干净环境构建一次。
- **`.dockerignore` 与 `COPY` 不一致**：忽略规则挡住的文件若被 `COPY` 明确引用，构建会直接失败；反之忘了忽略 `.venv`、`.env`、`data/`，构建上下文又大又带本地状态。两边要对照看。
- **卷权限对不上**：命名卷首次挂载时属主来自镜像里的 `/data`，若镜像里没提前建好并改属主，非 root 用户写不进数据库，表现为启动即报持久化错误。先建目录、改属主、再降权。
- **环境变量改了不重建**：改了 shell 里的变量但容器还是旧的，要 `docker compose up -d --force-recreate` 让新环境生效；只 `restart` 不会更新环境。
- **健康检查指向就绪探针**：依赖抖动导致容器被判不健康并重启循环。存活查进程，就绪查依赖，别混用。
- **把本地绑定当公网方案**：只绑 `127.0.0.1` 是本地部署的安全默认；要公网访问需要鉴权、TLS、限流与密钥管理的完整设计，不是把绑定改成 `0.0.0.0` 就完事。

## 验收标准

路线图对第 11 周的验收是六条：镜像可构建、容器可启动、配置密钥不硬编码、SQLite 有持久化、健康检查正常、外部客户端能完成任务。落到本项目即下方验收清单，判断口径如下：

- **可重复构建**：`Dockerfile` 以显式基础镜像与 `pyproject.toml` 为准，只拷运行时需要的文件；同一输入多次构建结果一致，依赖版本范围受约束。
- **非 root 与最小权限**：最终进程用户为 `app`，根文件系统只读，capabilities 全丢弃且禁止提权；校验工具的 `dockerfile.non_root` 与 `compose.privilege_hardening` 通过。
- **凭据不进镜像**：构建上下文排除 `.env` 等敏感文件，`Dockerfile` 与 `compose.yaml` 无凭据字面量，配置只从运行时环境注入；三项相关检查全部通过。
- **数据持久化**：SQLite 位于命名卷 `agent-data` 的 `/data` 下，容器重启、重建、甚至 `down` 后再 `up`，任务数据仍在；删数据必须是显式 `--volumes`。
- **健康与冒烟**：镜像与 Compose 都定义了指向 `/health` 的健康检查；冒烟探针能走通 `/health` 加一次真实 Agent 任务并核对结果。
- **暴露面受控**：发布端口只绑 `127.0.0.1`，未鉴权接口不意外暴露；公网部署的缺口（鉴权、TLS、限流、密钥管理）明写为限制。
- **未验项诚实标注**：本环境无 Docker 守护进程，真实构建与重启未执行，验收清单对应项保持未勾，待有 Docker 的机器补验——这一条本身也是验收的一部分。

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
