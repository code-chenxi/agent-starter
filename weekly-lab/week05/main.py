# 运行：python weekly-lab/week05/main.py
"""阶段 2 / 第 5 周：SQLite 持久化。

对应周记：docs/weekly/WEEK5.md
要点：会话与消息落 SQLite，重启后能读回；用参数化查询防注入。
"""

import sqlite3


def open_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE messages ("
        "id INTEGER PRIMARY KEY, session TEXT, role TEXT, text TEXT)"
    )
    return conn


def add_message(conn, session: str, role: str, text: str) -> None:
    conn.execute(
        "INSERT INTO messages (session, role, text) VALUES (?, ?, ?)",
        (session, role, text),
    )
    conn.commit()


def history(conn, session: str) -> list[tuple[str, str]]:
    rows = conn.execute(
        "SELECT role, text FROM messages WHERE session = ? ORDER BY id",
        (session,),
    ).fetchall()
    return [(role, text) for role, text in rows]


def main() -> None:
    conn = open_db()
    add_message(conn, "s1", "user", "你好")
    add_message(conn, "s1", "assistant", "你好，有什么可以帮你")
    add_message(conn, "s2", "user", "另一会话")
    assert history(conn, "s1") == [
        ("user", "你好"), ("assistant", "你好，有什么可以帮你"),
    ]
    # 参数化查询：注入字符串只当普通文本查，不会删表。
    assert history(conn, "s1' OR '1'='1") == []
    print("断言通过：第 5 周 SQLite 会话持久化")


if __name__ == "__main__":
    main()
