# 08 分页、筛选与排序

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套参考：`app-lab/08-pagination-filtering/main.py`（纯标准库，`python app-lab/08-pagination-filtering/main.py`）。项目落点：`app/persistence/repository.py` 的列表查询方法，`app/api/` 路由层用 `Query` 参数声明分页/筛选/排序入参。

> 列表接口是每个后端都绕不开的基本功：会话列表、消息历史、审批记录，全都要分页。本篇把 offset 分页与游标分页的取舍讲透，筛选与排序为什么必须走白名单，以及排序键不唯一时分页为什么会重复和遗漏。项目现在的列表查询多半是「全量返回」，数据量小的时候没事，但接口形状一旦被客户端依赖，再改分页方式就是破坏性变更——趁早把形状定对。

## 目标

- 能为一个列表接口选对分页方式：什么时候 offset 够用，什么时候必须游标；
- 理解 offset 分页在数据变动时跳行/重复的原理，并能复现；
- 筛选与排序字段一律白名单，知道排序字段为什么不能参数化；
- 排序键补决胜键，保证全序稳定，分页不重不漏；
- 接口响应形状定版：items + 分页元信息，参数有上限校验。

## 必要概念

### 为什么列表接口必须分页

不分页的列表接口有三个问题：响应体随数据量线性膨胀（消息历史迟早几万条）；数据库要把全量结果物化再传输；客户端渲染也扛不住。分页的本质是**把无界集合切成有界窗口**，并约定客户端如何请求下一窗。窗口的定位方式有两种主流：按位置（offset）和按锚点（cursor）。

### offset 分页：按位置切窗

`LIMIT 20 OFFSET 40` 表示跳过前 40 行取 20 行，对应接口参数 `page=3&size=20`。优点是简单、能跳页（直接请求第 50 页）、能报总数和总页数，管理后台的表格场景几乎都用它。

毛病有两个：

1. **深翻页慢**：数据库要先数过被跳过的行，`OFFSET 100000` 就是扫十万行扔掉。数据量大时越翻越慢，还常伴随全表排序。
2. **数据变动时错位**：offset 是位置而非锚点。翻页间隙有新数据插入到前面，后面所有行的位置后移一位，第 2 页的第一行就是第 1 页的最后一行——重复；有数据被删则跳过一行——遗漏。lab 里专门复现了这个场景并断言重复发生。

### 游标分页：按锚点切窗

游标分页记住上一页最后一行的排序键，下一页取「排序键严格大于游标」的前 N 行：

```sql
WHERE (created_at, id) > (?, ?)
ORDER BY created_at, id
LIMIT ?
```

插入新数据不影响已锚定的位置，所以翻页不重不漏；配合 `(created_at, id)` 复合索引，每页都是索引定位，深翻页也不慢。代价是：不能跳页、不能直接报总页数（要总数得单独 `COUNT`），只能顺着往下翻。消息流、动态流、日志流这类「一直往下滑」的场景正是它的主场；管理后台要跳页和总数，用 offset。

游标对客户端是不透明字符串：服务端把排序键编码（lab 用 base64 包 JSON）后返回 `next_cursor`，客户端原样带回。不要把游标设计成客户端能拼的明文参数，否则客户端会开始依赖它的内部结构，你以后想改排序键就成了破坏性变更。坏游标要明确报错，不能悄悄当第一页——那会让客户端陷入无限重复加载还查不出原因。

判断还有没有下一页的技巧是**多取一行**：要 20 行就查 21 行，拿到 21 行说明还有下一页，截断到 20 行返回，并用第 20 行生成游标。省掉一次 `COUNT` 查询。

### 排序必须全序：决胜键

分页正确的前提是排序结果确定。只按 `created_at` 排序时，同一秒写入的多行之间顺序未定，数据库两次查询可能给出不同次序，分页边界落在这些行中间就会重复或遗漏。解法是排序键末尾补唯一列做决胜键：`ORDER BY created_at, id`。游标里也要带上决胜键，比较用元组比较 `(created_at, id) > (?, ?)`。这条对 offset 同样成立。

### 筛选与排序走白名单

接口接受的筛选字段和排序字段必须白名单，原因分两层：

- **安全**：筛选值可以参数化（`?` 占位符）防注入，但**列名不能参数化**——`ORDER BY ?` 在 SQL 里不成立。排序字段只能由服务端把客户端传的字符串映射到固定列名，白名单映射是唯一安全做法。把用户输入拼进 `ORDER BY` 就是注入漏洞，lab 里断言了 `created_at; DROP TABLE ...` 被拒绝。
- **契约**：白名单即接口文档。客户端传了不支持的字段，明确报 422 比悄悄忽略好——悄悄忽略会让客户端以为筛选生效了，拿到全量数据还不自知。

筛选条件还要考虑索引：筛选字段没有索引时，每次查询全表扫描。给接口加筛选字段前先想它走哪个索引；复合索引的列序要与筛选+排序方式匹配（如按 `conversation_id` 筛、按 `created_at` 排，索引就是 `(conversation_id, created_at, id)`）。

### 参数校验与响应形状

分页参数必须设上限：`size` 不设上限，客户端传 `size=1000000` 就把分页的意义绕过去了。惯例是默认 20、上限 100，超限报 422 或截断到上限（二选一并写进文档）。`page` 从 1 开始还是 0 开始也要定版并保持全项目一致。

响应形状两种分页各一份，定版后不要混：

| 字段 | offset 分页 | 游标分页 |
| --- | --- | --- |
| `items` | 本页数据 | 本页数据 |
| `total` / `pages` | 有（单独 COUNT） | 无 |
| `page` / `size` | 回显请求值 | 只回显 size |
| `next_cursor` | 无 | 下一页游标，末页为 null |
| `has_more` | 可由 page<pages 推导 | 多取一行判定 |

### 与 Spring 对照

Java 世界这套由 Spring Data 封装：`Pageable`（page/size/sort）进、`Page<T>`（content/totalElements/totalPages）出，repository 方法签名加个 `Pageable` 参数就自动生成 `LIMIT/OFFSET` 与 COUNT 查询。对照如下：

| 概念 | FastAPI + 手写 SQL（本项目） | Spring Data JPA |
| --- | --- | --- |
| 分页参数 | `Query(page=1, size=20)` 自己声明校验 | `Pageable` 自动绑定 `?page=&size=&sort=` |
| offset 分页 | `LIMIT ? OFFSET ?` + 单独 COUNT | `Page<T>` 自动两条查询 |
| 游标分页 | 手写 `(created_at, id) > (?, ?)` | 无内置，靠 keyset 查询手写或第三方库 |
| 排序白名单 | 自己维护映射表 | `Sort` 属性名直接映射实体字段，传错抛异常 |
| 总数优化 | 自己决定要不要 COUNT | `Slice<T>` 不要总数，只判 hasNext（多取一行） |

注意 Spring 的 `sort` 参数默认是实体属性名直通，方便但等于把内部字段名暴露成接口契约；本项目手写反而有机会把白名单做干净。`Slice` 的「多取一行判 hasNext」与 lab 里游标分页的技巧是同一招。

### 深度分页与计数优化

offset 深翻页慢的根源是数据库必须先定位并数过被跳过的行。真遇到「管理后台要翻到第 500 页」的场景，优化手段按代价排序：先确认排序列有索引（无索引时每页都全表排序）；再考虑延迟关联——先用覆盖索引查出本页 id，再回表取整行，避免对被跳过的行做整行读取；最后才是产品层限制最大可翻页数（搜索引擎只给前几十页就是这个道理）。游标分页没有这个问题，因为它永远从锚点定位。

总数 COUNT 同样有优化空间：精确总数贵时可用近似值（PostgreSQL 的 `pg_class.reltuples` 估算行数），或只在第一页查总数、后续页复用客户端带回的值。先确认产品真的需要精确总数，再为它付性能账。

<details class="fold-quote"><summary>补充：总数 COUNT 要不要给</summary>

> `total` 不是免费的：大表上 `COUNT(*)` 带筛选条件可能比取数据本身还贵。管理后台的表格 UI 需要总页数，值得付这个钱；信息流场景客户端只关心「还有没有」，给 `has_more` 就够，别为了凑齐字段白跑 COUNT。还有一种折中是缓存近似总数（如搜索引擎的「约 1,200 条」），但那是产品决策，不是默认行为。定接口形状前先问客户端到底用不用 total。

</details>

<details class="fold-quote"><summary>补充：筛选条件组合与动态 SQL</summary>

> 筛选字段一多，WHERE 子句就要动态拼：条件可选、任意组合。拼的是子句结构（列名、运算符来自白名单），值永远走参数化占位符，这条线不能破。SQLAlchemy 的 `select().where()` 链式构建就是为此而生；手写 SQL 时用「条件片段列表 + 参数列表」平行收集，最后 `AND` 连接。千万不要用字符串格式化把值嵌进去，哪怕「这个值是内部生成的」——习惯一旦养成，下一个值就是用户输入。

</details>

## 动手任务

在 `app/` 自己的项目上做，按顺序执行（示例对象：会话列表或消息历史，选一个现在全量返回的列表接口改造）：

1. **跑参考示例**：`python app-lab/08-pagination-filtering/main.py`，确认白名单拒绝、offset 重复复现、游标不重不漏、坏游标拒绝四组断言都过；说清 offset 重复那组断言的原理。
2. **选分页方式**：给目标接口定版——要跳页/总数用 offset，顺滑加载用游标；把选择和理由写进接口 docstring。
3. **repository 加分页查询**：在 `app/persistence/repository.py` 加方法，筛选字段与排序字段走白名单映射，值全部参数化，排序键补 `id` 决胜键；游标版用元组比较、多取一行判 `has_more`。
4. **路由层声明参数**：在 `app/api/` 用 `Query` 声明 `page/size` 或 `cursor/size` 与筛选参数，`size` 设上限（如 `le=100`），非法筛选/排序字段返回 422。
5. **补索引**：按「筛选列 + 排序列 + id」的顺序给目标表加复合索引（走 07 篇的迁移纪律），用 `EXPLAIN QUERY PLAN` 确认查询走索引而非全表扫描。
6. **补测试**：在 `tests/` 覆盖：第一页/末页/空结果、size 超限被拒、未知筛选字段被拒、翻页间隙插入数据时游标版不重不漏（或 offset 版的已知行为被记录）、坏游标报 422。数据库用 `:memory:` 或临时文件。

## 代码示例

配套示例 `app-lab/08-pagination-filtering/main.py` 节选——游标编码与游标分页：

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

白名单筛选（未知字段明确拒绝，不悄悄忽略）：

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

## 验收标准

- [ ] 参考示例断言全过，能讲清 offset 在插入数据时为什么重复、游标为什么不会；
- [ ] 目标列表接口已分页，方式选择（offset/游标）有书面理由，响应形状与本篇表格一致；
- [ ] 筛选与排序字段白名单化：未知字段报 422，排序列名由服务端映射、值全部参数化；
- [ ] 排序键带 `id` 决胜键；游标不透明编码，坏游标报 422 而非回第一页；
- [ ] `size` 有上限校验，超限行为（拒绝或截断）与文档一致；
- [ ] 分页查询走复合索引，`EXPLAIN QUERY PLAN` 结果留档；
- [ ] 测试覆盖首末页、空结果、超限、未知字段、翻页间隙插入，全部通过。

## 常见坑

- **排序键不唯一**：只按时间排，同秒多行顺序未定，分页边界上重复/遗漏；永远补 `id` 决胜键。
- **排序字段拼 SQL**：列名不能参数化，把用户输入拼进 `ORDER BY` 是注入；白名单映射到固定列名。
- **size 不设上限**：`size=1000000` 一把绕过分页；默认 20、上限 100 写进校验。
- **未知筛选字段悄悄忽略**：客户端以为筛选了其实拿全量；明确 422。
- **游标明文可拼**：客户端依赖内部结构后改不动；不透明编码、原样带回。
- **坏游标回第一页**：客户端无限重复加载；明确报错。
- **信息流硬上 offset**：新数据不断插入，越翻重复越多；顺滑场景用游标。
- **每页都 COUNT 总数**：大表上 COUNT 比取数还贵；不用 total 就别查，用多取一行判 has_more。
- **筛选字段没索引**：加筛选前先想索引，复合索引列序与筛选+排序匹配。
