# 08 Pagination, Filtering, and Sorting

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/08-pagination-filtering/main.py` (pure standard library, `python app-lab/08-pagination-filtering/main.py`). Project targets: list query methods in `app/persistence/repository.py`, with pagination/filter/sort inputs declared as `Query` parameters in the `app/api/` routes.

> List endpoints are unavoidable backend basics: conversation lists, message history, approval records all need pagination. This article works through the offset-vs-cursor trade-off, why filtering and sorting must go through allowlists, and why pagination duplicates and skips rows when the sort key is not unique. The project's list queries mostly return everything today, which is fine at small scale — but once clients depend on an endpoint's shape, changing its pagination style is a breaking change. Set the shape right early.

## Goals

- Choose the right pagination style for a list endpoint: when offset suffices and when cursor is required;
- Understand why offset pagination skips/duplicates rows when data changes, and reproduce it;
- Put filter and sort fields behind allowlists, and know why sort fields cannot be parameterized;
- Add a tiebreaker to the sort key so ordering is total and pages neither overlap nor gap;
- Fix the response shape: items plus pagination metadata, with bounded parameters.

## Essential Concepts

### Why list endpoints must paginate

An unpaginated list endpoint has three problems: the response grows linearly with the data (message history eventually reaches tens of thousands of rows); the database must materialize and ship the full result; and the client cannot render it anyway. Pagination is about **cutting an unbounded set into bounded windows** and agreeing how the client asks for the next window. There are two mainstream ways to locate a window: by position (offset) and by anchor (cursor).

### Offset pagination: windows by position

`LIMIT 20 OFFSET 40` skips 40 rows and takes 20, matching `page=3&size=20`. It is simple, allows jumping to any page, and can report totals and page counts — which is why admin tables almost always use it.

It has two flaws:

1. **Deep pages are slow**: the database must count past the skipped rows; `OFFSET 100000` scans a hundred thousand rows and throws them away, usually with a full sort on top.
2. **It shifts when data changes**: offset is a position, not an anchor. If a new row is inserted ahead while paging, every later row moves one position back, and page 2 starts with page 1's last row — a duplicate. A deletion skips a row instead. The lab reproduces this scenario and asserts the duplicate happens.

### Cursor pagination: windows by anchor

Cursor pagination remembers the last row's sort key from the previous page and fetches the next N rows whose sort key is strictly greater:

```sql
WHERE (created_at, id) > (?, ?)
ORDER BY created_at, id
LIMIT ?
```

Inserts do not disturb the anchored position, so paging neither duplicates nor skips; with a composite `(created_at, id)` index every page is an index seek, so deep pages stay fast. The cost: no page jumping and no total page count (a total needs a separate `COUNT`) — you can only walk forward. Message feeds, activity streams, and log tails are its home turf; admin tables that need jumping and totals use offset.

The cursor is an opaque string to the client: the server encodes the sort key (the lab uses base64-wrapped JSON), returns it as `next_cursor`, and the client sends it back unchanged. Do not design the cursor as plaintext parameters the client can construct, or clients will depend on its internals and changing the sort key becomes a breaking change. A malformed cursor must error explicitly rather than silently restarting at page one — that traps clients in infinite duplicate loading with no diagnosable cause.

The trick for detecting a next page is to **fetch one extra row**: ask for 21 when you need 20; getting 21 means there is a next page, so truncate to 20 and build the cursor from the 20th row. That saves a `COUNT` query.

### Sorting must be total: the tiebreaker

Correct pagination requires deterministic ordering. Sorting by `created_at` alone leaves rows written in the same second unordered; two queries may return them in different orders, and a page boundary falling among them duplicates or skips rows. The fix is a unique final key: `ORDER BY created_at, id`. The cursor carries the tiebreaker too, compared as a tuple: `(created_at, id) > (?, ?)`. This applies to offset pagination just as much.

### Filtering and sorting go through allowlists

Accepted filter and sort fields must be allowlisted, for two reasons:

- **Safety**: filter values can be parameterized (`?` placeholders) against injection, but **column names cannot** — `ORDER BY ?` is not valid SQL. A sort field can only be mapped server-side from the client's string to a fixed column name, and an allowlist mapping is the only safe way. Concatenating user input into `ORDER BY` is an injection hole; the lab asserts that `created_at; DROP TABLE ...` is rejected.
- **Contract**: the allowlist is the API documentation. An unsupported field should return an explicit 422, not be silently ignored — silent ignoring lets clients believe filtering worked while receiving the full dataset.

Filters also need indexes: a filter field without an index means a full table scan per query. Before adding a filter field, decide which index serves it; composite index column order should match filter-plus-sort (filter by `conversation_id`, sort by `created_at` → index `(conversation_id, created_at, id)`).

### Parameter bounds and response shape

Pagination parameters need ceilings: without one, `size=1000000` bypasses pagination entirely. The convention is default 20, max 100, with over-limit requests either rejected with 422 or clamped — pick one and document it. Whether `page` starts at 1 or 0 must also be fixed once, project-wide.

Each style has its own response shape; fix it and do not mix:

| Field | Offset pagination | Cursor pagination |
| --- | --- | --- |
| `items` | This page's rows | This page's rows |
| `total` / `pages` | Yes (separate COUNT) | No |
| `page` / `size` | Echoed from request | Only size echoed |
| `next_cursor` | No | Next page's cursor, null on the last page |
| `has_more` | Derivable from page < pages | From the extra-row fetch |

### Comparison with Spring

In the Java world Spring Data wraps all this: `Pageable` (page/size/sort) in, `Page<T>` (content/totalElements/totalPages) out, and adding a `Pageable` parameter to a repository method auto-generates the `LIMIT/OFFSET` and COUNT queries:

| Concept | FastAPI + hand-written SQL (this project) | Spring Data JPA |
| --- | --- | --- |
| Pagination parameters | Declared and validated via `Query(page=1, size=20)` | `Pageable` auto-bound from `?page=&size=&sort=` |
| Offset pagination | `LIMIT ? OFFSET ?` plus a separate COUNT | `Page<T>` runs both queries automatically |
| Cursor pagination | Hand-written `(created_at, id) > (?, ?)` | Not built in; hand-written keyset queries or third-party libs |
| Sort allowlist | Your own mapping table | `Sort` property names map straight to entity fields; typos throw |
| Skipping the total | Your choice whether to COUNT | `Slice<T>` skips totals, only hasNext (extra-row fetch) |

Note that Spring's `sort` parameter passes entity property names straight through — convenient, but it exposes internal field names as API contract. Hand-writing it here is a chance to keep the allowlist clean. `Slice`'s "fetch one extra row for hasNext" is the same trick the lab uses for cursors.

### Deep pagination and count optimization

Offset deep paging is slow because the database must locate and count past every skipped row. When an admin UI genuinely needs page 500, optimize in order of cost: first confirm the sort columns are indexed (without an index every page sorts the whole table); then consider deferred joins — fetch this page's ids via a covering index first, then load full rows, avoiding whole-row reads for skipped rows; finally, cap the maximum page at the product level (search engines showing only the first few dozen pages do exactly this). Cursor pagination has none of this, since it always seeks from the anchor.

Total COUNTs can be optimized too: when exact totals are expensive, use approximations (PostgreSQL's `pg_class.reltuples` row estimate), or count only on the first page and let clients echo the value back afterwards. Confirm the product truly needs an exact total before paying its performance bill.

<details class="fold-quote"><summary>Supplement: should you provide a total COUNT?</summary>

> `total` is not free: on a large table, a filtered `COUNT(*)` can cost more than fetching the page itself. Admin table UIs need page counts and are worth the price; feed-style clients only care whether more exists, so `has_more` suffices — do not run COUNT just to fill in a field. A middle ground is cached approximate totals (search engines' "about 1,200 results"), but that is a product decision, not a default. Before fixing an endpoint's shape, ask whether the client actually uses total.

</details>

<details class="fold-quote"><summary>Supplement: combining filters and dynamic SQL</summary>

> With several optional filter fields, the WHERE clause is built dynamically: conditions optional, freely combined. What gets assembled is clause structure (column names and operators from the allowlist); values always travel as parameterized placeholders — that line must not break. SQLAlchemy's chainable `select().where()` exists for exactly this; with hand-written SQL, collect condition fragments and parameters in parallel lists and join with `AND`. Never format values into the string, even "internally generated" ones — once the habit forms, the next value will be user input.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order (pick a list endpoint that currently returns everything — conversation list or message history — and convert it):

1. **Run the reference example**: `python app-lab/08-pagination-filtering/main.py`, confirm the four assertion groups — allowlist rejection, offset duplicate reproduction, cursor no-duplicate-no-gap, malformed cursor rejection — all pass; explain the principle behind the offset-duplicate assertion.
2. **Choose the pagination style**: fix the choice for the target endpoint — offset if it needs jumping/totals, cursor for smooth scrolling — and write the choice and reasoning into the endpoint docstring.
3. **Add the paginated repository query**: in `app/persistence/repository.py`, map filter and sort fields through allowlists, parameterize all values, add the `id` tiebreaker; for cursor style use tuple comparison and the extra-row `has_more` check.
4. **Declare parameters in the route**: in `app/api/`, declare `page/size` or `cursor/size` plus filter parameters with `Query`, cap `size` (e.g. `le=100`), and return 422 for unknown filter/sort fields.
5. **Add the index**: create a composite index in "filter columns + sort columns + id" order (following article 07's migration discipline), and confirm with `EXPLAIN QUERY PLAN` that the query uses the index instead of a full scan.
6. **Add tests**: in `tests/`, cover first page / last page / empty result, over-limit size rejected, unknown filter field rejected, insert-during-paging behavior (cursor: no duplicates or gaps; offset: known behavior documented), malformed cursor returns 422. Use `:memory:` or a temp file for the database.

## Code Examples

Excerpt from the companion example `app-lab/08-pagination-filtering/main.py` — cursor encoding and cursor pagination:

```python
def encode_cursor(row: Message) -> str:
    """游标 = 最后一行的排序键，不透明编码后给客户端原样带回。"""
    raw = json.dumps({"created_at": row.created_at, "id": row.id})
    return base64.urlsafe_b64encode(raw.encode()).decode()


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
```

Allowlist filtering (unknown fields rejected explicitly, never silently ignored):

```python
FILTER_FIELDS = {"conversation_id", "role"}
SORT_FIELDS = {"created_at", "id"}


def apply_filters(rows: list[Message], filters: dict) -> list[Message]:
    unknown = set(filters) - FILTER_FIELDS
    if unknown:
        raise ValueError(f"不支持的筛选字段：{sorted(unknown)}")
    return [r for r in rows
            if all(getattr(r, k) == v for k, v in filters.items())]
```

## Acceptance Criteria

- [ ] The reference example's assertions all pass, and you can explain why offset duplicates rows under inserts and cursor does not;
- [ ] The target list endpoint is paginated, the style choice (offset/cursor) has a written rationale, and the response shape matches this article's table;
- [ ] Filter and sort fields are allowlisted: unknown fields return 422, sort columns are mapped server-side, all values parameterized;
- [ ] The sort key carries the `id` tiebreaker; cursors are opaque; malformed cursors return 422 instead of restarting at page one;
- [ ] `size` has an upper bound, and over-limit behavior (reject or clamp) matches the documentation;
- [ ] The paginated query uses a composite index, with `EXPLAIN QUERY PLAN` output on record;
- [ ] Tests cover first/last page, empty results, over-limit, unknown fields, and insert-during-paging, all passing.

## Common Pitfalls

- **Non-unique sort key**: sorting by timestamp alone leaves same-second rows unordered and page boundaries duplicate/skip; always add the `id` tiebreaker.
- **Concatenating sort fields into SQL**: column names cannot be parameterized; user input in `ORDER BY` is injection. Map through an allowlist to fixed column names.
- **Unbounded size**: `size=1000000` bypasses pagination in one shot; default 20, max 100, enforced in validation.
- **Silently ignoring unknown filter fields**: clients think filtering worked while receiving everything; return an explicit 422.
- **Plaintext, constructible cursors**: once clients depend on the internals you cannot change them; encode opaquely and echo back unchanged.
- **Malformed cursor restarting at page one**: clients loop forever on duplicates; error explicitly.
- **Offset pagination on a feed**: constant inserts mean ever more duplicates as you scroll; smooth-scrolling scenarios need cursors.
- **COUNTing the total on every page**: on large tables COUNT costs more than the fetch; if total is unused, skip it and detect has_more with the extra row.
- **Filter fields without indexes**: decide the index before adding the filter; composite column order must match filter-plus-sort.
