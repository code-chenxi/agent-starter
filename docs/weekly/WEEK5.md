# 第 5 周：SQLite 持久化

参考：配套代码 `agent-lab/04-persistence/main.py`；项目代码位置 `app/persistence/repository.py` 及会话、任务相关接口。本文为原创表述，例子自写。

周期：2026-12-19。预算：3–4 小时。目标：让会话、消息与任务执行状态在进程重启后依然保留，同时不把数据库细节泄漏到接口层。

**状态：已完成。** 全部 5 项任务与 6 项验收检查已于 2026-12-19 通过。

## 本节目标

- 能说清为什么 Agent 需要持久化，以及内存状态在重启后丢失意味着什么；
- 能设计 `conversations`、`messages`、`agent_tasks` 三张表，并用外键表达归属关系；
- 能通过 repository 层访问 SQLite，而不是在路由函数里直接写 SQL；
- 能理解任务状态机（`pending`、`running`、`completed`、`failed`）与终态不可变；
- 能把存储故障映射成稳定的 HTTP 503 错误，而不是把底层异常原样抛给调用方。

## 这周学什么

路线图第 5 周的学习内容是 SQLite 基础、表/主键/外键、CRUD、事务、会话与消息的数据关系、数据库访问层与业务逻辑分离、数据库 Session 生命周期。落到本项目就是下面这张清单，建议按顺序学，不要一上来就读 `repository.py` 的全部实现——它后来又长出了审批、幂等、保留策略等后续周次的逻辑，本周只看会话、消息、任务三条线。

| 知识点 | 在项目哪里看 | 学到什么程度算过 |
| --- | --- | --- |
| SQLite 是嵌入式库、一个文件一个库 | `app/persistence/repository.py` 的 `SQLiteRepository._connect()` | 能解释为什么不用单独起数据库服务、文件路径由谁决定 |
| 表、主键、外键 | 同文件的建表语句；`app/persistence/models.py` 的三个 Record 模型 | 能画出三张表的关系，指出哪列是外键 |
| CRUD 与参数化查询 | `create_conversation` / `get_conversation` / `list_conversations` / `add_message` / `list_messages` / `get_task` | 能自己写带 `?` 占位符的增查语句 |
| 事务与原子更新 | `_transaction()`、`complete_task()`、`fail_task()` | 能解释「要么全成、要么全回滚」和条件更新为什么防竞态 |
| WAL 与连接级 PRAGMA | `_connect()` 里的 `PRAGMA journal_mode=WAL`、`PRAGMA foreign_keys=ON` | 知道外键开关是每条连接都要开的 |
| repository 分层 | 路由只调 repository 方法，不出现 SQL | 能说清路由、业务、存储三层各管什么 |
| 任务状态机 | `models.py` 的 `TaskStatus` 字面量类型 | 能默写状态流转并指出终态 |
| 故障映射 | `PersistenceError` 与接口层的 503 映射 | 能区分「记录不存在」和「存储故障」两种失败 |

前置知识只需要阶段 0 的文件与异常、阶段 1 的路由与 Pydantic 模型；SQL 本周只用到建表、插入、按条件查询、条件更新四种句式，不需要先学完一本数据库教材。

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

### CRUD 如何对应到 repository 方法

把本周的接口和 repository 方法对上号，CRUD 就不再是抽象词：

- **Create**：`create_conversation(title)` 建会话；`add_message(...)` 往会话里追加一条带 `role` 的消息；`create_task(...)` 为一次运行建任务行，初始状态 `pending`。
- **Read**：`get_conversation(id)`、`list_conversations()`、`list_messages(conversation_id)`、`get_task(id)`。读不到时返回 `None`，由接口层转成 404——「查无此记录」是正常业务结果，不是异常。
- **Update**：`mark_task_running()`、`complete_task()`、`fail_task()` 推进任务状态；会话的 `updated_at` 随新消息刷新，列表才能按最近活跃排序。
- **Delete**：本周接口不提供删除。先想清楚级联语义（删会话要不要连消息和任务一起删）再开放删除，比先加个按钮再补规则安全。

注意 `app/persistence/models.py` 里 `ConversationRecord`、`StoredMessage`、`AgentTaskRecord` 都是 Pydantic 模型：数据库行先经 `_conversation_from_row()`、`_message_from_row()`、`_task_from_row()` 转成带类型的对象才离开 repository。`steps` 与 `usage` 在库里是序列化文本，读出时还原成 `list[dict]` 与 `dict[str, int]`；`TaskStatus` 用 `Literal` 把状态限制在五个取值内，写错状态字符串在模型层就会被拦下。

### 事务、连接与 Session 生命周期

`_connect()` 每打开一条连接就执行两条 PRAGMA：`journal_mode=WAL` 让读写可并行，`foreign_keys=ON` 打开外键检查。第二条最容易被忽略：SQLite 的外键约束默认关闭且是**连接级**设置，只在建表时声明 `REFERENCES` 并不会自动生效；新开一条连接忘了开，孤儿记录就能悄悄写进去。所以项目把这两句收进 `_connect()`，保证任何路径拿到的连接配置一致。

多步写入用 `_transaction()` 包起来：例如一次运行结束时要同时写助手消息、把任务置为 `completed`、记录用量与结束时间，这几步必须同生共死。进程在中间崩掉时，事务回滚，库里不会出现「消息存了但任务还停在 `running`」的半成品状态。读方法则在锁内用 `_fetch_one()` / `_fetch_all()` 把行物化成对象再返回（见下文「返回活游标」的坑）。

### 顺序为什么可信

消息历史的顺序不能靠时间戳猜：同一毫秒内写入的两条消息时间戳可能相同。`list_messages()` 按插入顺序返回，用户消息在前、助手回复在后，验收时逐条比对内容与角色即可。任务的 `created_at`、`started_at`、`finished_at` 三个时间戳则用来回答「排队等了多久、跑了多久」，`model_calls` 与 `usage` 记录这次运行花了多少模型调用与 token——这些字段本周只负责落库，后面做可观测性时直接复用。

## 动手练习

先跑配套示例，体会最小的落库与读回：

```bash
python agent-lab/04-persistence/main.py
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

### 分级练习（先示例、再项目、后自测）

1. **读示例**：打开 `agent-lab/04-persistence/main.py`，指出 `open_db()`、`add_message()`、`history()` 各对应 CRUD 的哪一类；把 `:memory:` 换成一个临时文件路径跑两次，观察第二次运行为什么会因表已存在而报错，再想想项目建表语句里的 `IF NOT EXISTS` 解决了什么。
2. **改示例**：给示例的 `messages` 表加一列时间戳并按它排序，故意让两条消息时间戳相同，看排序是否还稳定；再把 `history()` 的参数化查询改成字符串拼接（仅本地实验），验证注入字符串能查出全部行，改回来并写下差别。
3. **读项目**：在 `app/persistence/repository.py` 里只读 `_connect()`、`create_conversation()`、`add_message()`、`complete_task()` 四个方法，画出一次 `POST /agent` 从建任务到落库的调用顺序；再找 `complete_task()` 的条件更新，写出它防住的竞态场景。
4. **动手验证**：按上文 curl 流程建会话、发消息、查任务；停掉服务、用同一数据库文件重启，再查一遍；最后把 `AGENT_DATABASE_PATH` 指向一个不可写路径启动，确认拿到的是 503 与 `PERSISTENCE_ERROR` 而不是堆栈。
5. **自测题**：为什么外键要在每条连接上单独打开？`get_task()` 查不到为什么返回 `None` 而不是抛异常？任务已 `completed` 后迟到的失败回调为什么改不动它？

## 常见坑

- **在路由函数里直接写 SQL**：短期省事，长期让接口层和表结构耦合，换存储或写测试都痛苦；统一走 repository。
- **拼接 SQL 字符串**：把用户输入直接拼进查询就是注入漏洞；一律用 `?` 占位符参数化传参。
- **返回活游标**：锁释放或连接关闭后再取数会报错或读到不一致数据；先在锁内物化成对象再返回。
- **终态可被覆盖**：取消、超时、重复回调都可能在任务结束后姗姗来迟；用原子条件更新保证只有第一个终态转换生效。
- **测试污染真实库**：测试注入 `:memory:` 或临时文件，不要指向 `data/agent.db`。
- **把底层异常原样返回**：存储故障统一映射为 HTTP 503 与 `PERSISTENCE_ERROR`，细节只进带请求编号的日志。

- **以为声明外键就自动生效**：SQLite 外键是连接级开关，新连接必须执行 `PRAGMA foreign_keys=ON`；项目收进 `_connect()` 就是为了不漏。
- **只复制 `.db` 文件做备份**：WAL 模式下最新写入可能还在 `-wal` 日志文件里，只拷主文件会丢数据；停服务后再拷，或用 SQLite 的备份方式。
- **用时间戳给消息排序**：同毫秒写入会并列；按插入序返回才稳定。
- **把「查不到」当故障**：记录不存在返回 `None` 转 404，存储打不开才是 503，两者混为一谈会让调用方无法判断该重试还是改参数。
- **忘记提交或提交一半**：多步写入放进同一事务，异常时整体回滚，不要逐步 `commit()` 留下半成品。

## 验收标准

对照路线图第 5 周验收逐项自查，每项都要能拿出可复现的证据，而不是「感觉能用」：

| 验收项 | 怎么验 | 通过长什么样 |
| --- | --- | --- |
| 创建与查询会话 | `POST /conversations` 后 `GET /conversations` 与详情接口 | 新会话出现在列表，详情字段完整 |
| 保存消息历史 | 带 `conversation_id` 连续发两轮 | 消息顺序为 user/assistant 交替，内容无误 |
| 查询任务状态 | `GET /tasks/{id}` | 状态、步骤、用量、三个时间戳齐全 |
| 重启后数据保留 | 停服务、用同一文件重启再查 | 会话、消息、已完成任务都在 |
| 数据库异常有处理 | 数据库路径不可写时发请求 | HTTP 503 + `PERSISTENCE_ERROR`，日志带请求编号 |
| repository/API 有测试 | `.venv/bin/python -m pytest -q` | 全绿，且覆盖不存在、取消、外键回滚、重连持久化 |

自检口诀：重启不丢、顺序不乱、终态不改、故障不漏底。四句都能当场演示，本周才算真正过关。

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
