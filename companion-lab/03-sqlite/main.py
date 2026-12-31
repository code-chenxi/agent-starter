# 运行：python companion-lab/03-sqlite/main.py
"""配套知识 03-sqlite：内存库演示建表、参数化查询、事务回滚。"""

import sqlite3


def main() -> None:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL
        )
        """
    )
    # 参数化插入（绝不拼 SQL）
    for title in ["第一次对话", "车联网讨论", "学习计划"]:
        cur.execute("INSERT INTO conversations (title) VALUES (?)", (title,))
    conn.commit()

    rows = cur.execute(
        "SELECT id, title FROM conversations WHERE title LIKE ? ORDER BY id",
        ("%对话%",),
    ).fetchall()
    print("含「对话」的记录:", [(r["id"], r["title"]) for r in rows])
    assert len(rows) == 1 and rows[0]["title"] == "第一次对话"

    # 注入尝试被参数化挡住：当作普通字符串匹配，查不到
    evil = "' OR 1=1 --"
    rows = cur.execute(
        "SELECT * FROM conversations WHERE title = ?", (evil,)
    ).fetchall()
    print(f"注入字符串 {evil!r} 查询结果行数:", len(rows))
    assert len(rows) == 0

    # 事务回滚：故意失败后数据不变
    before = cur.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    try:
        cur.execute("INSERT INTO conversations (title) VALUES (?)", ("不应存在",))
        raise RuntimeError("模拟中途失败")
    except RuntimeError:
        conn.rollback()
    after = cur.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    print(f"回滚前后行数: {before} -> {after}")
    assert before == after == 3

    conn.close()
    print("断言通过：参数化查询与事务回滚均正确")


if __name__ == "__main__":
    main()
