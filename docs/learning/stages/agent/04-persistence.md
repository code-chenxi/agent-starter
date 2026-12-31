# 阶段 3 Agent 开发 · 04：对话持久化与任务管理

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`agent-lab/04-persistence/main.py`（纯标准库 sqlite3，`python agent-lab/04-persistence/main.py`）。项目落点：`app/persistence/repository.py`、`app/persistence/models.py`、`app/agent/execution.py`。项目记录：[WEEK5 SQLite 持久化](../../../weekly/WEEK5.md)——本节含该周全部任务与验收要点。数据库通用原理见阶段 2 第 02 节，本节讲 Agent 状态怎样落库。

## 本节目标

- 能说清为什么 Agent 需要持久化，以及内存状态在重启后丢失意味着什么；
- 能设计 `conversations`、`messages`、`agent_tasks` 三张表，并用外键表达归属关系；
- 能通过 repository 层访问 SQLite，而不是在路由函数里直接写 SQL；
- 能理解任务状态机（`pending`、`running`、`completed`、`failed`，及 `awaiting_approval`）与终态不可变；
- 能把存储故障映射成稳定的 HTTP 503 错误，而不是把底层异常原样抛给调用方。

## 这篇学什么

到第 03 节为止，Agent 的状态全在进程内存：重启后对话没了、任务查不到、审批记录消失——对演示够用，对真实使用不可接受。持久化把三类状态落进 SQLite：会话（多轮对话的容器）、消息（历史上下文）、任务（一次运行的生命周期与结果）。这也是后面审批落库、幂等声明、任务追踪的地基：没有持久化，可靠性无从谈起。

## 概念讲解

### 三张表与外键关系

`conversations(id, title, 时间戳)`、`messages(id, conversation_id→conversations, role, content, ...)`、`agent_tasks(id, conversation_id→conversations, status, steps, usage, 时间戳, ...)`，记录模型在 `app/persistence/models.py`（`ConversationRecord`、`StoredMessage`、`AgentTaskRecord` 等）。接口面：`POST /conversations`、`GET /conversations`、`GET /conversations/{id}`（含导出/重命名/删除等演进接口）、带 `conversation_id` 的 `POST /agent` 与 `/agent/stream`、 `GET /tasks/{id}` 查状态步骤用量时间戳。外键保证消息与任务不能挂在不存在的会话上；每条连接开 `PRAGMA foreign_keys=ON`（阶段 2 第 02 节）。消息按插入序返回，不用时间戳排序。

### repository 层隔离数据库细节

`SQLiteRepository` 的方法就是业务语言：`create_conversation`、`add_message`、`list_messages`、`prepare_execution`、`create_task`、`mark_task_running`、`complete_task` / `complete_task_with_message`、`fail_task`、`get_task`。普通与流式运行共用同一套持久化路径（`app/agent/execution.py` 的 `AgentExecutionStore` 编排准备、运行、收尾，含同一会话的轮次串行化 `ConversationTurnLocks`）。多步写入同事务：完成任务+写助手消息原子落库；用户消息在运行前先落、助手消息成功后落，失败时历史里留什么有明确语义而不是随缘。

### 任务状态机与终态不可变

任务生命周期：`pending → running → completed | failed`，高风险工具暂停时进 `awaiting_approval`（第 02 节），客户端断开落 `CLIENT_DISCONNECTED` 失败（第 07 节）。终态不可变靠原子条件更新：`UPDATE ... WHERE status IN ('pending','running')`，只有第一个终态转换生效；取消、超时、重复回调迟到时改不了已完成结果。示例的 `transition()` 就是这个写法。进程重启时，遗留的非终态任务由启动对账 `reconcile_interrupted_work()` 收尾成明确终态，而不是永远停在 running 没人知道死在哪。

### 存储故障的错误映射

查不到返回 `None` 转 404；存储打不开/写失败抛 `PersistenceError` 转 HTTP 503 + `PERSISTENCE_ERROR`，细节只进带 request_id 的日志。数据库路径不可写时发请求应得到 503 而不是堆栈。备份走 `app/persistence/backup.py` 的正规路径（WAL 模式只拷 `.db` 文件会丢 `-wal` 里的最新写入）；保留期清理 `prune_terminal_history()` 只动终态历史且默认关闭、显式开启。

### 事务、连接与顺序为什么可信

回顾阶段 2 第 02 节并落到本节：参数化查询防注入；锁内物化结果再返回，不递活游标；测试注入 `:memory:`/临时文件不污染真实库；顺序靠自增 id；并发同会话轮次串行化防历史交错。CRUD 对应关系：创建会话/消息/任务是 INSERT，列表/详情是 SELECT，状态转换是条件 UPDATE，删除会话级联清理由 repository 在事务内完成。

## 动手练习

1. 跑示例：三表外键、终态不可变、重连保留三组断言逐条对照代码。
2. 起服务建会话、连发两轮、查 `GET /tasks/{id}`，停服务用同一数据库文件重启再查，确认都在。
3. 把数据库路径指到不可写位置发请求，确认 503 + `PERSISTENCE_ERROR` 且日志带 request_id。
4. 读 `prepare_execution` 与 `complete_task_with_message`，标出事务边界与状态转换条件。

## 常见坑

- 路由里直接写 SQL；拼接 SQL 字符串注入；返回活游标。
- 终态可被覆盖：迟到回调改掉已完成结果；用原子条件更新。
- 测试污染真实库；底层异常原样返回调用方。
- 声明外键不开连接开关；只复制 `.db` 做备份丢 WAL 数据。
- 用时间戳给消息排序同毫秒并列；把查不到当故障或把故障当查不到。
- 多步写入逐步 commit 留半成品；取消后不落终态任务永远 running。

## 验收（含原 WEEK5 任务与验收要点）

原任务：①SQLite schema、带类型记录模型、repository 层；②会话创建/列表/详情接口；③普通与流式运行持久化消息与任务生命周期；④验证任务查询、记录不存在、重启保留、存储故障；⑤记录 schema、接口与验证方式。项目记录见 [WEEK5](../../../weekly/WEEK5.md)。

自测验收（口诀：重启不丢、顺序不乱、终态不改、故障不漏底）：

- [ ] `POST/GET /conversations` 与详情接口正常，新会话出现在列表；
- [ ] 带 conversation_id 连发两轮，消息 user/assistant 交替顺序无误；
- [ ] `GET /tasks/{id}` 状态、步骤、用量、时间戳齐全；
- [ ] 同一 SQLite 文件重建应用后会话、消息、已完成任务都在；
- [ ] 存储故障映射 503 + `PERSISTENCE_ERROR` 并带关联日志；
- [ ] repository 与接口测试覆盖成功、失败、不存在、取消、外键回滚、重连持久化；
- [ ] 示例断言全过。
