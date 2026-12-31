# 第 5 周：SQLite 持久化

参考：配套代码 `weekly-lab/week05/main.py`；项目代码位置 `app/persistence/repository.py` 及会话、任务相关接口。本文为原创表述，例子自写。

周期：2026-12-19。预算：3–4 小时。目标：让会话、消息与任务执行状态在进程重启后依然保留，同时不把数据库细节泄漏到接口层。

**状态：已完成。** 全部 5 项任务与 6 项验收检查已于 2026-12-19 通过。

## 本节目标

- 能说清为什么 Agent 需要持久化，以及内存状态在重启后丢失意味着什么；
- 能设计 `conversations`、`messages`、`agent_tasks` 三张表，并用外键表达归属关系；
- 能通过 repository 层访问 SQLite，而不是在路由函数里直接写 SQL；
- 能理解任务状态机（`pending`、`running`、`completed`、`failed`）与终态不可变；
- 能把存储故障映射成稳定的 HTTP 503 错误，而不是把底层异常原样抛给调用方。

## 概念讲解

### 为什么需要持久化

前几周的 Agent 把会话和任务都放在进程内存里：服务一重启，历史消息、任务进度、用量统计全部消失，用户也无法回看之前聊了什么。本周把这些状态落到 SQLite 文件里，进程重启后重新打开同一个文件即可读回全部记录。选 SQLite 的原因很实际：它是嵌入式数据库，不需要单独部署服务，一个文件就是整个库，适合单机项目和学习场景；同时它支持事务、外键和 WAL 日志模式，足够撑起真实的并发读写需求。

### 三张表与外键关系

数据模型拆成三张表，靠外键串起来：

- `conversations`：会话编号、标题、创建与更新时间戳；
- `messages`：所属会话编号、角色（`role`）、内容、创建时间戳；
- `agent_tasks`：所属会话编号、请求编号、状态、输入与输出、错误详情、序列化后的步骤与用量、模型调用次数，以及各阶段的时间戳。

外键保证消息和任务一定挂在一个真实存在的会话下，不会出现「孤儿记录」。删除或写入时如果引用了不存在的会话，数据库会直接拒绝，这比在应用层逐个检查更可靠。表结构开启 WAL 模式：写入先记日志，读操作不必等写操作完成，读写可以并行，重启后也能靠日志恢复到一致状态。

### repository 层隔离数据库细节

SQLite 只通过 `app/persistence/repository.py` 访问，路由函数不直接拼 SQL。这样做有两点好处：一是接口层只关心「创建会话」「列出会话」「查任务」这类业务动作，不需要知道表名和列名；二是测试时可以注入 `:memory:` 内存库或 pytest 的临时文件，不碰真实数据文件。默认数据库文件是 `data/agent.db`，可用环境变量 `AGENT_DATABASE_PATH` 改到别处。

repository 的读方法还有一个细节：它在持有锁期间把查询行全部物化成普通对象再返回，而不是把活的 SQLite 游标交出去。游标和连接、锁的生命周期绑在一起，调用方稍不注意就会在锁已释放、连接已关闭后才去取数据，引发难以复现的错误；先物化再返回，边界就干净了。

### 任务状态机与终态不可变

每次 Agent 运行对应一条 `agent_tasks` 记录，状态依次流转：`pending`（待执行）→ `running`（执行中）→ `completed`（完成）或 `failed`（失败）。普通运行和流式运行都会走同一套落库逻辑，用户消息和成功的助手回复按顺序存入 `messages`，任务的步骤、用量和时间戳则通过 `GET /tasks/{id}` 对外暴露。

计划外加固的一点是：`completed` 与 `failed` 这两个终态不可再被改写。完成和失败都用原子条件更新完成——只有当前状态还不是终态时更新才生效，因此迟到的取消信号或重复执行的处理器并发跑时，也只有第一个终态转换能赢，后来者不会把已完成任务改成失败，反之亦然。

审批的创建同样是一次原子状态转换：只有 `pending` 或 `running` 的任务才能进入 `awaiting_approval`。这样已结束的任务不会凭空多出一个待审批记录，也不会被迟到的处理器「复活」。

### 存储故障的错误映射

数据库打不开、文件损坏、磁盘写满这类存储故障，不应该以原始异常的形式暴露给调用方。项目把它们统一映射为 HTTP 503，错误码为 `PERSISTENCE_ERROR`，并在日志里带上关联的请求编号，方便事后排查。503 表示「服务暂时不可用」，语义上也贴合存储层故障：请求本身没问题，是服务端状态出了状况。

## 动手练习

先跑配套示例，体会最小的落库与读回：

```bash
python weekly-lab/week05/main.py
```

示例用 `:memory:` 建一张 `messages` 表，写入两个会话的消息后断言能按会话读回历史，并验证参数化查询能挡住注入字符串（把 `s1' OR '1'='1` 当普通文本查，结果为空）。注意示例里所有 SQL 都用 `?` 占位符传参，这是防注入的基本功。

再到项目里动手，任务要点如下：

1. 建 schema 与带类型的记录模型，写 repository 层封装全部 SQL；
2. 暴露会话的创建、列表、详情三个接口；
3. 让普通与流式两种 Agent 运行都落库消息与任务生命周期；
4. 验证任务查询、记录不存在、重启后数据还在、存储故障四类情况；
5. 把 schema、接口与验证方式写进文档。

手动验证一遍完整链路：

```bash
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'
# 从响应里复制 conversation_id 和 task_id

curl -s http://127.0.0.1:8000/conversations
curl -s http://127.0.0.1:8000/conversations/<conversation_id>
curl -s http://127.0.0.1:8000/tasks/<task_id>
```

重启服务后重复上面两个 `GET` 请求，数据应仍然可用。后续请求 `/agent` 或 `/agent/stream` 时带上 `conversation_id`，新消息和新任务会追加到同一个会话里。

## 常见坑

- **在路由函数里直接写 SQL**：短期省事，长期让接口层和表结构耦合，换存储或写测试都痛苦；统一走 repository。
- **拼接 SQL 字符串**：把用户输入直接拼进查询就是注入漏洞；一律用 `?` 占位符参数化传参。
- **返回活游标**：锁释放或连接关闭后再取数会报错或读到不一致数据；先在锁内物化成对象再返回。
- **终态可被覆盖**：取消、超时、重复回调都可能在任务结束后姗姗来迟；用原子条件更新保证只有第一个终态转换生效。
- **测试污染真实库**：测试注入 `:memory:` 或临时文件，不要指向 `data/agent.db`。
- **把底层异常原样返回**：存储故障统一映射为 HTTP 503 与 `PERSISTENCE_ERROR`，细节只进带请求编号的日志。

## 本周任务

- [x] W05-T01（[Issue #97](https://github.com/code-chenxi/agent-starter/issues/97) /
  [PR #102](https://github.com/code-chenxi/agent-starter/pull/102)）添加 SQLite
  schema、带类型的记录模型与 repository 层。
- [x] W05-T02（[Issue #98](https://github.com/code-chenxi/agent-starter/issues/98) /
  [PR #103](https://github.com/code-chenxi/agent-starter/pull/103)）暴露会话的创建、
  列表与详情接口。
- [x] W05-T03（[Issue #99](https://github.com/code-chenxi/agent-starter/issues/99) /
  [PR #104](https://github.com/code-chenxi/agent-starter/pull/104)）为普通与流式
  Agent 运行持久化消息与任务生命周期。
- [x] W05-T04（[Issue #100](https://github.com/code-chenxi/agent-starter/issues/100) /
  [PR #105](https://github.com/code-chenxi/agent-starter/pull/105)）验证任务查询、
  记录不存在、重启后数据保留与存储故障。
- [x] W05-T05（[Issue #101](https://github.com/code-chenxi/agent-starter/issues/101) /
  [PR #106](https://github.com/code-chenxi/agent-starter/pull/106)）记录 schema、
  接口、持久化行为与验证方式。

## 验收清单

- [x] `POST /conversations`、`GET /conversations` 与
  `GET /conversations/{id}` 均可正常工作。
- [x] 用户消息与成功的助手消息按顺序存储。
- [x] Agent 任务依次经过 `pending`、`running`、`completed` 或 `failed`，
  `GET /tasks/{id}` 能暴露状态、步骤、用量与时间戳。
- [x] 用同一个 SQLite 文件重建应用后，全部记录仍然保留。
- [x] 存储故障映射为 HTTP 503 与 `PERSISTENCE_ERROR`，并带关联日志。
- [x] repository 与接口测试覆盖成功、失败、记录不存在、取消、
  回滚安全的外键，以及重连后持久化。

## 运行与验证

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 的验证结果：**97 passed**，全程离线。其中一次运行用临时数据库完成任务、关闭应用，再用同一文件新建应用，验证会话、消息与已完成任务都还在。

## 小结

本周把 Agent 的状态从进程内存搬进了 SQLite：三张表加外键表达会话、消息与任务的关系，repository 层把 SQL 关在门内，任务状态机用原子条件更新守住终态，存储故障则统一映射为 503。持久化打好地基后，下一周的审批记录和评估结果才有地方落。
