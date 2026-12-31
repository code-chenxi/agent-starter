# 04 对话持久化与任务管理

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/04-persistence/main.py`。项目落点：`app/persistence/`、`app/agent/execution.py`。数据库通用原理见阶段 2 第 02 节。

## 目标

- 会话、消息、任务落 SQLite，重启不丢；
- 路由不写 SQL，经 repository 访问；
- 任务状态机明确，终态不可变；
- 存储故障映射 503，不漏底层异常。

## 必要概念

### 三张表与外键

`conversations(id, title, 时间戳)`、`messages(id, conversation_id→conversations, role, content, …)`、`agent_tasks(id, conversation_id→conversations, status, steps, usage, 时间戳, …)`，记录模型在 `app/persistence/models.py`。外键保证消息/任务不能挂在不存在的会话上，每条连接开 `PRAGMA foreign_keys=ON`；消息按插入序（自增 id）返回，不用时间戳排序。

```python
SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, title TEXT);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, conversation_id TEXT NOT NULL
        REFERENCES conversations(id),
    role TEXT NOT NULL, content TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agent_tasks (
    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL
        REFERENCES conversations(id),
    status TEXT NOT NULL, result TEXT);
"""
```

### repository 层

`SQLiteRepository` 方法是业务语言：`create_conversation`、`add_message`、`list_messages`、`prepare_execution`、`create_task`、`mark_task_running`、`complete_task_with_message`、`fail_task`、`get_task`。普通与流式共用同一持久化路径（`app/agent/execution.py` 的 `AgentExecutionStore`，含同会话轮次串行化）。多步写入同事务：完成任务+写助手消息原子落库；用户消息运行前先落、助手消息成功后落。

### 任务状态机与终态不可变

`pending → running → completed | failed`，高风险暂停进 `awaiting_approval`（02 节），断开落 `CLIENT_DISCONNECTED`（07 节）。终态不可变靠原子条件更新：只有非终态能转换，迟到的取消/回调改不了已完成结果。重启时遗留非终态任务由 `reconcile_interrupted_work()` 收尾成明确终态，不永远停在 running。

```python
    def transition(self, task_id: str, new_status: str,
                   result: str | None = None) -> bool:
        """原子条件更新：只有非终态能转换，第一个终态生效。

        返回 False 表示任务已是终态（迟到的取消/回调不覆盖结果）。
        """
        with self._conn:
            cur = self._conn.execute(
                "UPDATE agent_tasks SET status = ?, result = ?"
                " WHERE id = ? AND status IN ('pending', 'running')",
                (new_status, result, task_id))
        return cur.rowcount == 1
```

### 错误映射与备份

查不到返回 `None` → 404；存储打不开/写失败抛 `PersistenceError` → HTTP 503 + `PERSISTENCE_ERROR`，细节只进带 request_id 的日志。备份走 `app/persistence/backup.py`（WAL 模式只拷 `.db` 会丢 `-wal` 里的最新写入）；保留期清理只动终态历史、默认关闭。

```python
repo.close()
# 模拟重启：同一文件重连，会话/消息/任务都在
reopened = Repository(path)
assert reopened.history("c1") == [
    ("user", "你好"), ("assistant", "你好，有什么可以帮你")]
assert reopened.get_task("t1") == ("completed", "101")
reopened.close()
```

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例，对照三表外键、终态不可变、重连保留三组断言：`python agent-lab/04-persistence/main.py`。
2. `app/persistence/models.py` + `repository.py`：建三表 schema 与记录模型；实现会话/消息/任务的 repository 方法，参数化查询、锁内物化结果（不返回活游标）、连接开外键与 WAL。
3. 任务状态机：`create_task` → `mark_task_running` → `complete_task_with_message` / `fail_task`，转换全用原子条件更新；启动对账收尾遗留非终态任务。
4. `app/agent/execution.py`：普通与流式运行共用准备→运行→收尾编排，同会话轮次串行化防历史交错。
5. 接口：`POST/GET /conversations`、`GET /conversations/{id}`、带 `conversation_id` 的 `POST /agent` 与 `/agent/stream`、`GET /tasks/{id}`（状态、步骤、用量、时间戳）。
6. 错误映射：不存在→404，存储故障→503 + `PERSISTENCE_ERROR`；测试注入 `:memory:`/临时文件，不污染真实库。

## 验收标准

- [ ] 示例断言全过；
- [ ] 建会话后出现在 `GET /conversations` 列表；带 conversation_id 连发两轮，消息 user/assistant 交替顺序无误；
- [ ] `GET /tasks/{id}` 状态、步骤、用量、时间戳齐全；
- [ ] 停服务、用同一数据库文件（`AGENT_DATABASE_PATH`）重启，会话/消息/已完成任务都在；
- [ ] 对已完成任务再发取消/失败转换，结果不变（终态不可变）；
- [ ] 数据库路径指到不可写位置发请求，得 503 + `PERSISTENCE_ERROR`，日志带 request_id、无堆栈外泄；
- [ ] `.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- 会话搜索与导出：按关键词搜历史对话，导出为 Markdown。
- 上下文压缩：长对话自动摘要旧消息，保留关键事实，token 占用可控。
- 多端一致：同一会话两个客户端打开，消息不丢不重。

验收：搜得到、导得出；聊 50 轮后仍记得开头关键信息且不超上下文。

## 常见坑

- 路由里直接写 SQL；拼接 SQL 注入；返回活游标。
- 终态可被覆盖；取消后不落终态，任务永远 running。
- 声明外键不开连接开关；用时间戳给消息排序；只拷 `.db` 备份丢 WAL。
- 多步写入逐步 commit 留半成品；测试污染真实库。
- 把查不到当故障、把故障当查不到；底层异常原样返回。
