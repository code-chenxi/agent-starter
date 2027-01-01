# 07 Database Migrations (Alembic)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/07-alembic-migrations/main.py` (pure standard-library sqlite3, `python app-lab/07-alembic-migrations/main.py`). Project targets: the existing hand-written `_migrate_*` migration path in `app/persistence/repository.py`; once SQLAlchemy is adopted, migration files live in a top-level `alembic/` directory.

> Article 02 already added a table with hand-written migrations: step-by-step upgrades by version number, idempotent, no data loss. This article explains the topic thoroughly enough to move to Alembic: why migrations must be versioned, how the revision chain is organized, how far autogenerate can be trusted, and how to change tables online without downtime. The project has no SQLAlchemy yet, so do not force it in just to learn; master the principles and their mapping to the hand-written version first, and the move to PostgreSQL later becomes a direct translation.

## Goals

- Explain why schema changes must go through versioned migrations instead of manual `ALTER TABLE` against a live database;
- Understand the revision chain: every migration has a unique id, points at its parent, and the database records its current version;
- Write both `upgrade` and `downgrade` directions and verify data survives the round trip;
- Know the limits of autogenerate: which changes it cannot see and which it generates wrongly;
- Master the safe order for adding/changing columns online (add, backfill, then tighten) to avoid table locks and old/new code incompatibility.

## Essential Concepts

### Why migrations must be versioned

Application code is versioned by Git, and the database schema evolves too: new tables, columns, indexes, constraints. The difference is that a database cannot be `git checkout`-ed back — it holds real data, so structural changes must happen in place on existing data, and must run in the same order in every environment: development, testing, production.

Hand-editing a production database with `ALTER TABLE` has three flaws:

1. **Not reproducible**: what changed lives only in the operator's memory and shell history; a new environment cannot be rebuilt, and test and production silently drift apart;
2. **Not reversible**: when a release goes wrong there is no ready-made inverse operation, only improvised SQL under pressure;
3. **Decoupled from code**: the code already expects the new schema, one environment forgot the change, and it blows up at runtime with `no such column`.

Versioned migrations turn every schema change into a numbered script that travels with the code through Git, review, and deployment. At deploy time the tool compares "the database's current version" with "the latest version the code expects" and applies the missing scripts in order. **Schema change stops being an ops action and becomes a code asset** — that is the entire reason migration tools exist.

### The revision chain: how migrations are organized

Each Alembic migration is a Python file, called a revision, containing three things:

- `revision`: the migration's unique id (a random hex string by default, or a sequence like `0002` if you prefer);
- `down_revision`: the parent revision's id, `None` for the first migration;
- `upgrade()` and `downgrade()`: the forward and backward operations.

All revisions form a chain through `down_revision`. The database holds an `alembic_version` table with a single row: the current revision id. `alembic upgrade head` walks the chain from the current version to its end (the head); `alembic downgrade -1` steps back once, running the current revision's `downgrade()`.

The companion lab demonstrates the same structure: `Migration(revision, down_revision, upgrade, downgrade)` plus an `alembic_version` table, with `Migrator.upgrade("head")` stepping forward, each step in one transaction with the version update. The hand-written version (article 02) stores an integer in `PRAGMA user_version`; the idea is identical, except Alembic's chain can express branching and merging where an integer cannot.

### Branching: two people write migrations at once

The classic accident of a chain is a fork: you and a teammate both write a migration on top of `0002`, and the chain now has two heads. Alembic refuses to upgrade with `Multiple head revisions are present` and asks for an `alembic merge` revision to join the lines. The lab's `validate_chain()` encodes this rule as an assertion: anything other than exactly one head is an error.

Prevention is process: migration files are reviewed with the feature branch, and before merging you pull the latest migrations from main and re-parent your `down_revision` onto the newest head. Sequence-style revision ids (like `0003`) also collide under parallel development, which is exactly why Alembic defaults to random strings.

### Autogenerate: how far to trust it

Alembic's selling point is `alembic revision --autogenerate`: it diffs the SQLAlchemy model declarations (metadata) against the database's actual schema and drafts the migration. The lab's `schema_diff()` is the minimal version of that diff: columns declared in the model minus actual columns are additions, and vice versa.

But it is only a draft. The following cases need manual fixes:

| Change | What autogenerate does | Risk |
| --- | --- | --- |
| New table/column/index | Generated correctly | Low; review and go |
| Column rename | Sees "drop old + add new" | **Data loss if run as-is**; rewrite as rename |
| Table rename | Same as above | Same as above |
| Column type change | Detected on most databases | Limited on SQLite; often needs table rebuild |
| `NOT NULL` without default | Generated, but existing rows make it fail | Add nullable, backfill, then tighten |
| Data migration (rewriting rows) | Completely invisible | Must be hand-written in upgrade |
| Check constraints/triggers/views | Detected incompletely | Hand-write, and drop symmetrically in downgrade |

The takeaway: autogenerate saves typing, not thinking. Review the draft line by line, and wherever `drop_column` / `drop_table` appears, ask "do we really mean to delete this?"

### The safe order for online schema changes

Changing tables in production involves two concerns: **lock duration** and **old/new code coexistence** (during a rolling deploy, old instances still run old code). The safe sequence for adding a required column is the three-step expand-contract:

1. **Expand**: add the column as nullable (or with a default); old code neither writes it nor breaks;
2. **Backfill**: new code starts writing/reading the column; a script fills in existing rows;
3. **Contract**: once no NULLs remain, add the `NOT NULL` constraint; drop the old column only after old code is fully retired.

Doing it in one step — "add column + NOT NULL + no default" — makes the migration fail on existing rows; renaming a column in one step breaks every old instance instantly. A local SQLite project feels none of this pressure, but build the principle now so it is ready when PostgreSQL goes online.

### Comparison with Spring / Flyway

The Java world's mainstream tools are Flyway (deepest Spring Boot integration) and Liquibase:

| Concept | Alembic | Flyway | This project's hand-written version |
| --- | --- | --- | --- |
| Migration unit | Revision file (Python) | `V2__add_pinned.sql` (SQL) | `_migrate_*` method |
| Version record | `alembic_version` table | `flyway_schema_history` table | `PRAGMA user_version` |
| Upgrade trigger | `alembic upgrade head` | Runs automatically at app startup | Runs automatically at startup |
| Rollback | `downgrade()` per revision | No undo in community edition; rely on backups / forward fixes | Not done in article 02; demonstrated in this lab |
| Auto-generation | Autogenerate diffs the models | None; pure hand-written SQL | None |
| Checksum | None (editing an applied migration goes unnoticed) | Yes; editing an applied script errors out | None |
| Branching | Merge revision | Version collisions caught in review | Impossible (single integer sequence) |

Two differences matter. Flyway's checksum forces the habit "never edit a shipped migration; fix mistakes with a new one" — a good habit to keep voluntarily under Alembic. And Flyway community edition has no rollback, reflecting the industry consensus that **forward fixes beat rollbacks**: a written `downgrade` is mainly for local round trips and tests, not something to bet production recovery on.

### Migration vs deployment order: which goes first

Whether migrations or new code deploy first depends on the change type; there is no universal answer:

- **Purely additive changes** (new table, nullable column, index): run the migration first, then ship code. Old code ignoring the new column is fine, and the structure is ready when new code arrives.
- **Drops/renames**: ship code that no longer depends on the old structure first (stop reading/writing the old column), confirm old instances are fully retired, then run the drop migration. Dropping first breaks old instances on the spot.
- **Backfills**: migrations change structure only; backfill with a separate batched script to avoid long table-locking transactions, and new code must tolerate NULLs until backfill completes.

Write the order into the release checklist instead of deciding on the spot. In automated pipelines, migration usually runs as its own pre-release step that aborts the deploy on failure — old code continuing to serve beats new code going live on a half-finished schema. This project's hand-written migrations run automatically at startup, collapsing the ordering question into "new code migrates on boot": fine for single-instance personal use, but rolling multi-instance deploys would have instances racing to migrate, at which point migration must become a separate, locked step.

One more easily missed point: **a migration must be executable while old code is still serving**. Adding a column with a default is transparent to old code; adding a unique constraint requires confirming no duplicate rows exist first, or the migration fails midway and leaves the schema half-changed. Before running each migration, ask: while this runs, will the currently serving old code be affected?

### Migration file review checklist

When a migration file enters a PR, the reviewer checks each item:

- Are upgrade and downgrade symmetric, truly restoring structure on rollback;
- Any `drop_column` / `drop_table`, and is the dropped thing really unwanted;
- Before adding a unique constraint, has existing data been deduplicated;
- How large is the table getting an index; does it need concurrent index builds;
- Is data backfill batched, or will it lock the table in a long transaction;
- Does `down_revision` hang off the current latest head, with no fork;
- Was the round trip verified locally on a database copy with old data, not only on an empty database.

The checklist's value is turning incident experience into process: every item corresponds to a class of migration accident that has really happened.

<details class="fold-quote"><summary>Supplement: how seriously should you write downgrade?</summary>

> Locally, downgrade is genuinely useful: switching branches, re-running migrations, and verifying round trips without deleting the database. In production, though, running a downgrade usually means discarding data written after the migration (dropping a column drops its data), so most teams write a new migration to fix forward instead. A practical standard: write a downgrade for every migration and verify the round trip locally (as the lab does); for drop-column/drop-table migrations, note in the file that downgrade restores structure only, not data, so nobody believes in a lossless rollback.

</details>

<details class="fold-quote"><summary>Supplement: SQLite's ALTER TABLE limits</summary>

> SQLite's `ALTER TABLE` is weak: adding a column works, but changing a column type, adding constraints, or dropping a column (older versions) requires the rebuild dance — create new table, copy data, drop old table, rename. Alembic provides batch mode (`op.batch_alter_table`) to generate those steps. Hand-written migrations in this project must follow the same rebuild flow for such changes, minding foreign-key switches and index recreation. The lab's `0002` downgrade uses `DROP COLUMN`, which needs a reasonably new SQLite (3.35+); on older environments it must be rewritten as a rebuild.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order (the project uses hand-written migrations today; land the chain idea there first):

1. **Run the reference example**: `python app-lab/07-alembic-migrations/main.py`, confirm the four assertion groups — chain validation, upgrade/downgrade round trip, fork detection, schema diff — all pass; read `validate_chain()` and `Migrator` alongside and state what each part maps to in Alembic.
2. **Inventory the existing migrations**: open `app/persistence/repository.py` and list the current `_migrate_*` steps: version number, what each does, and the default given to existing rows; confirm every step is safe to run repeatedly (idempotent).
3. **Add a migration with a downgrade**: add a column to an existing table (e.g. `conversations.archived`) with a default in upgrade, plus a matching rollback function that drops it; test on a copy of an old-version database: after upgrade old data is intact and the new column holds the default; after rollback the column is gone and data remains; upgrading again still works.
4. **Simulate a fork**: temporarily hang two migration steps off the same parent and confirm lab-style validation detects two heads; think through how a real merge would look, then restore the single chain.
5. **Write down the migration discipline**: in a README under `app/persistence/` or the module docstring, record three rules: never edit a shipped migration, fix forward with a new one; required columns go "nullable → backfill → tighten"; every migration ships a downgrade verified locally.
6. **(Optional) Rehearse with real Alembic**: in a scratch directory, run SQLAlchemy + Alembic against a toy database through `init → revision --autogenerate → upgrade head → downgrade -1 → history`; deliberately rename a column, see what autogenerate produces, and rewrite it as a rename by hand. Do not touch the project's own dependencies.

## Code Examples

Excerpt from the companion example `app-lab/07-alembic-migrations/main.py` — the migration unit and chain validation:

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

The core autogenerate diff (model columns vs actual columns):

```python
def schema_diff(conn: sqlite3.Connection, table: str,
                model_columns: set[str]) -> dict[str, set[str]]:
    actual = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    return {"add": model_columns - actual, "drop": actual - model_columns}
```

## Acceptance Criteria

- [ ] You can name the three flaws of manual schema edits (not reproducible, not reversible, decoupled from code) and how versioned migrations fix each;
- [ ] The reference example's assertions all pass, and you can point at the code to explain the revision chain, `alembic_version`, head, and forks;
- [ ] The project gains a migration step with both upgrade and downgrade, verified on an old-database copy: upgrade keeps old data, rollback restores structure, re-upgrade works;
- [ ] You can list at least three autogenerate blind spots (renames, data migrations, NOT NULL without default) and what manual review watches for;
- [ ] You can recite the three-step online sequence for required columns (expand → backfill → contract) and what each step prevents;
- [ ] The migration discipline is written into the project docs: shipped migrations are never edited; mistakes are fixed forward.

## Common Pitfalls

- **Editing a shipped migration**: other environments already ran the old version; your edit makes schemas diverge undetectably. Fix mistakes with a new migration.
- **Running autogenerate output unchecked**: a column rename becomes drop-plus-add and data is lost on the spot; any `drop_*` demands manual confirmation.
- **Adding a NOT NULL column with no default**: the migration fails on existing rows; go nullable, backfill, then tighten.
- **Writing downgrade but never testing it**: the rollback function itself turns out buggy exactly when needed; verify one round trip per migration locally.
- **Importing business code into migrations**: a migration must be self-contained and use the schema as of its time, not import current models — models change later and old migrations stop running.
- **Ignoring index-build locks on big tables**: on PostgreSQL a plain `CREATE INDEX` blocks writes; large tables need `CONCURRENTLY`. Local SQLite has no such issue; remember it when switching databases.
- **Testing migrations only on an empty database**: an empty database upgrading cleanly proves nothing about one with data; test on a copy with old rows to surface default/constraint problems.
- **Treating rollback as the production safety net**: drop-style migrations cannot restore data; production incidents call for forward fixes, with backups as the last line.
