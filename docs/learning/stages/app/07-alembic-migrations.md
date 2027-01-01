# 07 数据库迁移（Alembic）

索引：[学习索引](../../README.md)（勾选在工作台/思维导图）。配套参考：`app-lab/07-alembic-migrations/main.py`（纯标准库 sqlite3，`python app-lab/07-alembic-migrations/main.py`）。项目落点：`app/persistence/repository.py` 现有的手写 `_migrate_*` 迁移路径；引入 SQLAlchemy 后迁移文件放仓库根 `alembic/` 目录。

> 02 篇已经用手写迁移给项目加过表：按版本号逐级升级、幂等、老数据不丢。本篇把这件事讲透到能迁移到 Alembic 的程度：为什么迁移必须版本化、revision 链怎么组织、autogenerate 能信几分、线上改表怎么做到不停机。项目现在没有 SQLAlchemy，不必为了学而硬引入；先把原理和手写版对照关系吃透，真换 PostgreSQL 那天直接平移。

## 目标

- 说清「改表结构」为什么必须走版本化迁移，而不是连上数据库手工 `ALTER TABLE`；
- 理解 revision 链：每个迁移有唯一 id、指向父版本，数据库里记着当前版本；
- 能写 upgrade 与 downgrade 两个方向，并验证往返后数据不丢；
- 知道 autogenerate 的能力边界：哪些变更它看不见、哪些会生成错；
- 掌握线上加列/改列的安全顺序（先加后填再收紧），避免锁表与新旧代码不兼容。

## 必要概念

### 为什么迁移要版本化

应用代码有 Git 管版本，数据库 schema 同样在演进：加表、加列、加索引、改约束。问题在于，数据库不像代码那样能 `git checkout` 回去——它里面装着真实数据，结构变更必须在已有数据上原地完成，还要在开发、测试、生产每个环境里以同样的顺序执行一遍。

手工连生产库敲 `ALTER TABLE` 的毛病有三个：

1. **不可复现**：改了什么只存在于操作者的记忆和终端历史里，新环境搭不出来，测试环境和生产悄悄漂移；
2. **不可回滚**：上线后发现问题，没有现成的逆操作，只能临场再敲一遍 SQL，还容易敲错；
3. **与代码脱节**：代码已经按新 schema 写了，某个环境忘了改表，运行时才爆 `no such column`。

版本化迁移把每次 schema 变更写成一个带版本号的脚本，随代码一起进 Git、一起评审、一起部署。部署时工具对比「数据库当前版本」与「代码期望的最新版本」，把中间缺的脚本按顺序补跑。**schema 变更从运维动作变成代码资产**，这是迁移工具存在的全部理由。

### revision 链：迁移如何组织

Alembic 的每个迁移是一个 Python 文件，叫一个 revision，包含三样东西：

- `revision`：本迁移的唯一 id（默认是随机十六进制串，也可以改成 `0002` 这样的序号）；
- `down_revision`：父版本的 id，第一个迁移为 `None`；
- `upgrade()` 与 `downgrade()`：向前与向后两个方向的操作。

所有 revision 通过 `down_revision` 串成一条链。数据库里有一张 `alembic_version` 表，只存一行：当前所在的 revision id。`alembic upgrade head` 就是沿链从当前版本一路执行到链尾（head）；`alembic downgrade -1` 是回退一步，执行当前 revision 的 `downgrade()`。

配套 lab 用同样的结构演示：`Migration(revision, down_revision, upgrade, downgrade)` 加一张 `alembic_version` 表，`Migrator.upgrade("head")` 逐级向前、每一步与改版本号同事务。手写版（02 篇）用 `PRAGMA user_version` 存整数版本，本质相同，只是 Alembic 用链代替整数，于是能表达分叉与合并。

### 分叉：两个人同时写迁移

链式结构最常见的事故是分叉：你和同事都基于 `0002` 各写了一个迁移，链出现两个 head。Alembic 会拒绝 upgrade 并报 `Multiple head revisions are present`，要求先 `alembic merge` 生成一个合并 revision 把两条线收拢。lab 里的 `validate_chain()` 把这条规则写成了断言：head 不是恰好一个就报错。

预防靠流程：迁移文件随功能分支一起评审，合并前先把主干最新迁移拉下来、把自己的 `down_revision` 改挂到最新 head 上。序号式 revision（如 `0003`）在并行开发时还会撞号，Alembic 默认用随机串正是为了躲开这一点。

### autogenerate：能信几分

Alembic 的卖点是 `alembic revision --autogenerate`：它比对 SQLAlchemy 模型声明（metadata）与数据库真实 schema 的差集，自动生成迁移草稿。lab 里的 `schema_diff()` 就是这个比对的最小版：模型声明的列减去实际的列是待加、反过来是待删。

但它只是草稿，以下情况必须人工改：

| 变更 | autogenerate 表现 | 风险 |
| --- | --- | --- |
| 新增表/列/索引 | 正确生成 | 低，审一遍即可 |
| 列改名 | 看成「删旧列 + 加新列」 | **直接执行丢数据**，须手改为 rename |
| 表改名 | 同上 | 同上 |
| 改列类型 | 多数数据库能检出 | SQLite 等支持有限，常需重建表 |
| 加 `NOT NULL` 无默认值 | 生成了但老数据会让它失败 | 先加可空列、回填、再收紧 |
| 数据迁移（刷存量数据） | 完全看不见 | 必须手写在 upgrade 里 |
| check 约束/触发器/视图 | 检出不全 | 手写并在 downgrade 对称删除 |

结论：autogenerate 省的是打字，不是思考。生成后逐行审，尤其盯着 `drop_column` / `drop_table` 出现的地方问一句「这真是要删吗」。

### 线上改表的安全顺序

生产环境改表要考虑两件事：**锁表时长**和**新旧代码共存**（滚动部署时，旧实例还在跑旧代码）。加一个必填列的安全顺序是三步走，也就是常说的 expand-contract：

1. **扩展**：加可空列（或带默认值），旧代码不写它也不报错；
2. **回填**：新代码开始双写/读新列，脚本把存量数据刷齐；
3. **收紧**：确认无空值后加 `NOT NULL` 约束，旧代码全部下线后再删旧列。

反过来一步到位「加列 + NOT NULL + 无默认值」，老数据立刻让迁移失败；「改名列」一步到位，旧实例当场全挂。SQLite 本地项目没这些压力，但原理要先建立，换 PostgreSQL 上线时直接用。

### 与 Spring / Flyway 对照

Java 世界的主流是 Flyway（Spring Boot 集成最深）和 Liquibase，对照如下：

| 概念 | Alembic | Flyway | 本项目手写版 |
| --- | --- | --- | --- |
| 迁移单元 | revision 文件（Python） | `V2__add_pinned.sql`（SQL） | `_migrate_*` 方法 |
| 版本记录 | `alembic_version` 表 | `flyway_schema_history` 表 | `PRAGMA user_version` |
| 升级命令 | `alembic upgrade head` | 应用启动自动执行 | 启动时自动执行 |
| 回滚 | 每 revision 写 `downgrade()` | 社区版不支持 undo，靠备份/前向修复 | 02 篇未做，本篇 lab 演示 |
| 自动生成 | autogenerate 比对模型 | 无，纯手写 SQL | 无 |
| 校验和 | 无（改已执行迁移不会被发现） | 有 checksum，改已执行脚本直接报错 | 无 |
| 分叉处理 | merge revision | 版本号撞车靠评审拦截 | 不存在（单人整数递增） |

两个值得注意的差异：Flyway 的 checksum 机制逼着你「已上线的迁移永不修改、错了就写新迁移修正」，这是好习惯，Alembic 没有强制也要自觉遵守；Flyway 社区版没有回滚，业界主流观点本就是**前向修复优于回滚**——downgrade 写出来主要用于本地开发往返和测试，不该把生产回滚押在它身上。

### 迁移与部署顺序：先迁移还是先发代码

部署时迁移与新代码谁先谁后，取决于变更类型，没有一刀切答案：

- **纯加法变更**（加表、加可空列、加索引）：先跑迁移、再发新代码。旧代码不认识新列也无所谓，新代码上线时结构已就绪。
- **删除/改名类变更**：先发不依赖旧结构的新代码（停止读写旧列），确认旧实例全部下线后，再跑删列迁移。反过来先删列，旧实例当场报错。
- **数据回填类**：迁移只做结构，回填用独立脚本分批跑，避免长事务锁表；回填完成前新代码要能容忍空值。

把顺序写进发布清单而不是靠临场判断。自动化部署流水线里，迁移通常作为独立步骤在发版前执行并设失败即中止——迁移失败时旧代码继续服务，远好过新代码带着半成品 schema 上线。本项目手写迁移在启动时自动执行，等于把顺序问题简化成「新代码启动即迁移」，单实例自用可以，多实例滚动部署时多个实例同时跑迁移会撞车，那时要把迁移抽成独立步骤并加锁。

另一个常被忽略的点：**迁移脚本本身要能在旧版本代码还在跑时执行**。加列带默认值对旧代码透明；加唯一约束前先确认存量数据无重复，否则迁移中途失败、schema 停在中间状态。每个迁移执行前想一遍：它跑的时候，正在服务的旧代码会不会受影响。

### 迁移文件评审清单

迁移文件进 PR 时，评审者逐项核对：

- upgrade 与 downgrade 是否对称，回退后结构真的还原；
- 有没有 `drop_column` / `drop_table`，删的是不是真不要了；
- 加唯一约束前存量数据是否已去重；
- 加索引的表大小如何，大表是否需要并发建索引；
- 数据回填是否分批，会不会长事务锁表；
- `down_revision` 是否挂在当前最新 head 上，有没有分叉；
- 本地是否用带老数据的库副本验过往返，而不是只在空库跑过。

这份清单的价值在于把事故经验固化成流程：每一项都对应一类真实发生过的迁移事故。

<details class="fold-quote"><summary>补充：downgrade 到底要不要认真写</summary>

> 本地开发时 downgrade 很有用：切分支、重跑迁移、验证往返都不用删库重建。但生产环境真出事，执行 downgrade 往往意味着丢掉迁移后写入的新数据（删列就是删数据），多数团队选择写一个新迁移前向修复。实用标准：每个迁移都写 downgrade 并在本地验证往返（lab 就是这么验的）；删列/删表类迁移的 downgrade 只能恢复结构、恢复不了数据，这一点要在迁移文件注释里写明，别给人「能无损回滚」的错觉。

</details>

<details class="fold-quote"><summary>补充：SQLite 改表的特殊限制</summary>

> SQLite 的 `ALTER TABLE` 能力弱：加列可以，改列类型、加约束、删列（旧版本）都要走「建新表 → 拷数据 → 删旧表 → 改名」的重建流程，Alembic 为此提供 batch mode（`op.batch_alter_table`）自动生成重建步骤。本项目手写迁移时遇到这类变更，同样要按重建流程写，并注意重建期间外键开关与索引的重建。lab 里 `0002` 的 downgrade 用了 `DROP COLUMN`，需要较新的 SQLite（3.35+），老环境跑不过时就得换重建写法。

</details>

## 动手任务

在 `app/` 自己的项目上做，按顺序执行（项目现为手写迁移，先在手写版上把链式思想落地）：

1. **跑参考示例**：`python app-lab/07-alembic-migrations/main.py`，确认版本链校验、upgrade/downgrade 往返、分叉检测、schema 差集四组断言都过；对照读 `validate_chain()` 与 `Migrator`，说清每块对应 Alembic 的什么。
2. **盘点现有迁移**：打开 `app/persistence/repository.py`，把现有 `_migrate_*` 步骤列成清单：每一步的版本号、做了什么、老数据默认值是什么；确认每一步重复执行都不报错（幂等）。
3. **加一步带 downgrade 的迁移**：给现有表加一列（如 `conversations.archived`），upgrade 加列带默认值，另写对应的回退函数删列；用一个旧版本数据库副本实测：升级后老数据在、新列为默认值；回退后列消失、数据还在；再升级一次仍正常。
4. **模拟分叉**：临时把两步迁移都挂到同一父版本，跑 lab 式校验确认能检出两个 head；想清楚真实项目里 merge 的做法，再把代码改回单链。
5. **写迁移纪律**：在 `app/persistence/` 的 README 或模块 docstring 里写下三条：已发布的迁移不修改、错了写新迁移；加必填列走「可空 → 回填 → 收紧」；每个迁移写 downgrade 并本地验往返。
6. **（可选）真装 Alembic 演练**：在临时目录用 SQLAlchemy + Alembic 对一个玩具库走一遍 `init → revision --autogenerate → upgrade head → downgrade -1 → history`，故意把列改名看 autogenerate 生成什么，再手改成 rename。不要动项目现有依赖。

## 代码示例

配套示例 `app-lab/07-alembic-migrations/main.py` 节选——迁移单元与链校验：

```python
@dataclass
class Migration:
    revision: str                      # 本次迁移的唯一 id，如 "0002"
    down_revision: str | None          # 父版本；第一个迁移为 None
    upgrade: Callable[[sqlite3.Connection], None]
    downgrade: Callable[[sqlite3.Connection], None]
    description: str = ""
```

```python
def upgrade(self, target: str = "head") -> None:
    """逐级向前执行 upgrade；每一步与版本记录同事务，失败整体回滚。"""
    revisions = [m.revision for m in self._ordered]
    stop = len(revisions) if target == "head" else revisions.index(target) + 1
    start = revisions.index(self.current()) + 1 if self.current() else 0
    for m in self._ordered[start:stop]:
        with self._conn:           # DDL + 改版本号，一个事务
            m.upgrade(self._conn)
            self._set_current(m.revision)
```

autogenerate 的核心比对（模型列 vs 实际列求差集）：

```python
def schema_diff(conn: sqlite3.Connection, table: str,
                model_columns: set[str]) -> dict[str, set[str]]:
    actual = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    return {"add": model_columns - actual, "drop": actual - model_columns}
```

## 验收标准

- [ ] 能说清手工改表三个毛病（不可复现、不可回滚、与代码脱节）与迁移版本化如何逐个解决；
- [ ] 参考示例断言全过，能指着代码说清 revision 链、`alembic_version`、head、分叉各对应什么；
- [ ] 项目新增一步迁移含 upgrade 与 downgrade，用旧库副本实测往返：升级老数据不丢、回退结构还原、再升级正常；
- [ ] 能列出 autogenerate 至少三类不可靠场景（改名、数据迁移、NOT NULL 无默认值），并说清人工审查盯什么；
- [ ] 能背出线上加必填列三步顺序（扩展 → 回填 → 收紧）及每步防的是什么；
- [ ] 迁移纪律已写进项目文档：已发布迁移不改、错了前向修复。

## 常见坑

- **修改已上线的迁移**：别人环境已执行过旧版，你改了内容，两边 schema 从此不一致且无从发现；错了就写新迁移修正。
- **autogenerate 生成完直接跑**：列改名被生成成删列加列，数据当场丢；`drop_*` 出现必人工确认。
- **加 NOT NULL 列不给默认值**：表里有老数据迁移必失败；先可空、回填、再收紧。
- **downgrade 写了从不验**：真要用时才发现回退函数本身有 bug；每个迁移本地验一次往返。
- **迁移里混业务代码**：迁移应自包含，只用当时版本的表结构，不 import 现行模型——模型以后变了，旧迁移就跑不起来了。
- **大表加索引不考虑锁**：PostgreSQL 上普通 `CREATE INDEX` 会锁写，大表要用 `CONCURRENTLY`；SQLite 本地无此问题，换库时别忘。
- **只在空库上测迁移**：空库升级成功不代表有数据的库能升；用带老数据的副本测，才测得出默认值与约束问题。
- **把回滚当生产兜底**：删列类迁移回滚恢复不了数据；生产事故优先前向修复，备份才是最后防线。
