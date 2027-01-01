# 运行：python app-lab/08-pagination-filtering/main.py
"""阶段 2 应用开发 · 08：分页、筛选与排序（纯标准库等价演示）。

真实接口里这套逻辑落在 repository 的查询上（SQL 的 WHERE / ORDER BY /
LIMIT），FastAPI 侧用 Query 参数声明。这里用内存列表等价演示：
- offset_page()   ≈ LIMIT ? OFFSET ?，对应 Spring Data 的 Pageable/Page
- cursor_page()   ≈ WHERE (created_at, id) > (?, ?) ORDER BY ... LIMIT ?
- apply_filters() ≈ 白名单筛选字段 + 参数化条件（防注入、防乱传字段）
- sort 白名单     ≈ ORDER BY 字段不能参数化，只能映射到固定列名
核心结论：offset 分页在数据变动时会跳行/重复；游标分页锚定最后一行
的排序键，翻页期间插入新数据也不会错位。
"""

import base64
import json
from dataclasses import dataclass


@dataclass
class Message:
    id: int
    conversation_id: int
    role: str
    created_at: int          # 用整数时间戳简化；真实项目是 ISO 字符串


# 筛选与排序都走白名单：接口只接受这些字段名，其余直接拒绝。
FILTER_FIELDS = {"conversation_id", "role"}
SORT_FIELDS = {"created_at", "id"}


def apply_filters(rows: list[Message], filters: dict) -> list[Message]:
    unknown = set(filters) - FILTER_FIELDS
    if unknown:
        raise ValueError(f"不支持的筛选字段：{sorted(unknown)}")
    return [r for r in rows
            if all(getattr(r, k) == v for k, v in filters.items())]


def apply_sort(rows: list[Message], sort: str = "created_at",
               descending: bool = False) -> list[Message]:
    if sort not in SORT_FIELDS:
        raise ValueError(f"不支持的排序字段：{sort}")
    # 排序键必须唯一确定顺序：created_at 可能相同，补 id 做决胜键，
    # 否则同一批数据两次查询顺序可能不同，分页就会重复/遗漏。
    return sorted(rows, key=lambda r: (getattr(r, sort), r.id),
                  reverse=descending)


def offset_page(rows: list[Message], page: int, size: int) -> dict:
    """offset 分页：简单、可跳页、能报总数；深翻页慢且怕数据变动。"""
    if page < 1 or not 1 <= size <= 100:
        raise ValueError("page 从 1 开始，size 在 1..100")
    total = len(rows)
    start = (page - 1) * size
    return {
        "items": rows[start:start + size],
        "page": page, "size": size, "total": total,
        "pages": (total + size - 1) // size,
    }


def encode_cursor(row: Message) -> str:
    """游标 = 最后一行的排序键，不透明编码后给客户端原样带回。"""
    raw = json.dumps({"created_at": row.created_at, "id": row.id})
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor: str) -> tuple[int, int]:
    try:
        data = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        return int(data["created_at"]), int(data["id"])
    except Exception as exc:
        raise ValueError("游标不合法") from exc


def cursor_page(rows: list[Message], size: int,
                cursor: str | None = None) -> dict:
    """游标分页：取排序键严格大于游标的前 size 行，多取一行判 has_more。"""
    if not 1 <= size <= 100:
        raise ValueError("size 在 1..100")
    ordered = apply_sort(rows)
    if cursor is not None:
        key = decode_cursor(cursor)
        ordered = [r for r in ordered if (r.created_at, r.id) > key]
    window = ordered[:size + 1]        # 多取 1 行判断还有没有下一页
    items = window[:size]
    return {
        "items": items,
        "next_cursor": encode_cursor(items[-1]) if len(window) > size else None,
        "has_more": len(window) > size,
    }


def seed() -> list[Message]:
    return [Message(i, 1, "user" if i % 2 else "assistant", 1000 + i // 3)
            for i in range(1, 26)]     # 25 条，created_at 有重复值


def main() -> None:
    rows = seed()

    # 筛选 + 排序 + offset 分页的基本盘
    filtered = apply_sort(apply_filters(rows, {"role": "user"}))
    page1 = offset_page(filtered, page=1, size=5)
    assert page1["total"] == 13 and page1["pages"] == 3
    assert [m.id for m in page1["items"]] == [1, 3, 5, 7, 9]
    try:
        apply_filters(rows, {"content": "x"})   # 白名单外字段拒绝
        raise AssertionError("未知筛选字段应被拒绝")
    except ValueError:
        pass
    try:
        apply_sort(rows, "created_at; DROP TABLE messages")
        raise AssertionError("排序注入应被拒绝")
    except ValueError:
        pass

    # offset 的毛病：翻页间隙插入一条更靠前的数据，第 2 页会重复一行
    before = offset_page(apply_sort(rows), page=1, size=10)["items"]
    rows2 = rows + [Message(26, 1, "user", 999)]   # 新数据排到最前
    after = offset_page(apply_sort(rows2), page=2, size=10)["items"]
    assert before[-1].id == after[0].id            # 重复出现了

    # 游标分页同样场景：锚定最后一行，不重复、不遗漏
    first = cursor_page(rows, size=10)
    assert first["has_more"] and first["next_cursor"]
    second = cursor_page(rows2, size=10, cursor=first["next_cursor"])
    ids = [m.id for m in first["items"] + second["items"]]
    assert len(ids) == len(set(ids)) == 20
    third = cursor_page(rows2, size=10, cursor=second["next_cursor"])
    assert [m.id for m in third["items"]] == [21, 22, 23, 24, 25]
    assert third["has_more"] is False and third["next_cursor"] is None

    # 坏游标明确报错，而不是悄悄从头开始
    try:
        cursor_page(rows, size=10, cursor="not-a-cursor!!")
        raise AssertionError("坏游标应被拒绝")
    except ValueError:
        pass

    print("断言通过：白名单筛选/排序、offset 跳页重复复现、"
          "游标分页不重不漏、坏游标拒绝")
    print("对照项目：app/persistence/repository.py 的列表查询；"
          "接口层在 app/api/ 用 Query 声明参数")


if __name__ == "__main__":
    main()
