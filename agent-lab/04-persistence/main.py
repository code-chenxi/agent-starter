# 运行：python agent-lab/04-persistence/main.py
"""阶段 3 Agent 开发 · 04：对话持久化与任务管理（纯标准库）。

改编 weekly-lab/week05：conversations/messages/agent_tasks 三表
+ 外键、repository 隔离 SQL、任务状态机终态不可变、重连后数据
还在。对应项目：app/persistence/repository.py 的 SQLiteRepository
（create_conversation / add_message / create_task / complete_task
等）与 app/persistence/models.py 的记录模型。
"""

import sqlite3
import tempfile
from pathlib import Path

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


class Repository:
    def __init__(self, path: str) -> None:
        self._conn = sqlite3.connect(path)
        self._conn.execute("PRAGMA foreign_keys = ON")  # 每条连接都要开
        self._conn.executescript(SCHEMA)

    def create_conversation(self, cid: str, title: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO conversations VALUES (?, ?)", (cid, title))

    def add_message(self, cid: str, role: str, content: str) -> None:
        with self._conn:  # 外键保证消息不能挂在不存在的会话上
            self._conn.execute(
                "INSERT INTO messages (conversation_id, role, content)"
                " VALUES (?, ?, ?)", (cid, role, content))

    def history(self, cid: str) -> list[tuple[str, str]]:
        # 按插入序（自增 id）排序，不用时间戳，同毫秒也不乱
        return self._conn.execute(
            "SELECT role, content FROM messages"
            " WHERE conversation_id = ? ORDER BY id", (cid,)).fetchall()

    def create_task(self, task_id: str, cid: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT INTO agent_tasks VALUES (?, ?, 'pending', NULL)",
                (task_id, cid))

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

    def get_task(self, task_id: str):
        return self._conn.execute(
            "SELECT status, result FROM agent_tasks WHERE id = ?",
            (task_id,)).fetchone()

    def close(self) -> None:
        self._conn.close()


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "agent.db")
        repo = Repository(path)
        repo.create_conversation("c1", "第一轮")
        repo.add_message("c1", "user", "你好")
        repo.add_message("c1", "assistant", "你好，有什么可以帮你")
        repo.create_task("t1", "c1")
        assert repo.transition("t1", "running")
        assert repo.transition("t1", "completed", "101")
        assert not repo.transition("t1", "failed", "迟到的失败")
        assert repo.get_task("t1") == ("completed", "101")  # 终态不可变
        try:
            repo.add_message("不存在", "user", "x")
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("外键应拒绝孤儿消息")
        repo.close()
        # 模拟重启：同一文件重连，会话/消息/任务都在
        reopened = Repository(path)
        assert reopened.history("c1") == [
            ("user", "你好"), ("assistant", "你好，有什么可以帮你")]
        assert reopened.get_task("t1") == ("completed", "101")
        reopened.close()
    print("断言通过：三表外键、消息顺序、终态不可变、重启保留")
    print("对照项目：SQLiteRepository 与 GET /tasks/{id}、/conversations")


if __name__ == "__main__":
    main()
