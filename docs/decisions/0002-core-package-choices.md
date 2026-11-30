# 0002 — Choices made while building the core package and schema (T-1.2)

- Status: `needs-owner-review`
- Date: 2026-11-30
- Task: T-1.2
- Affects: `src/tc/core/`, `db/`, `tools/gen_settings.py`, `tools/ddl_from_spec.py`

None of these changes a value, rule, or table in the spec. Each fills a gap the spec leaves to the builder.

## 1. Table-mirroring types arrive with the task that writes their table

`TECH-DESIGN.md` §9 lists `Signal`, `Recommendation`, and `EventRecord` with "…" and points to the tables.
T-1.2 builds every type whose fields §9 gives in full. Each table-mirroring type is added by the first task
that writes its table (for example `Signal` in T-4.2). This avoids writing types twice.

## 2. Settings classes are generated from `config/defaults.yaml`

`tools/gen_settings.py` writes `src/tc/core/settings_models.py`, one frozen class per section. Every key is
required and unknown keys are refused. A test fails when the YAML and the classes drift apart. The
alternative was hand-writing about 90 classes and keeping them in step by hand.

## 3. The first migration is generated from `DATA-MODEL.md`

`tools/ddl_from_spec.py` expands the spec's compact table notation into `db/migrations/sql/0001_initial.sql`.
`db/migrations/0001_initial.py` applies it. A test fails when the spec and the SQL drift apart. The Alembic
environment is in `db/alembic/`, so `db/migrations/` holds only revisions, as the task's Build line names.

## 4. `bar_1m` is not yet partitioned by day

`DATA-MODEL.md` notes that `bar_1m` is "partitioned by day; 10 sessions kept". Partitioning and retention
belong with live ingest and the nightly jobs, so they are left to T-1.6 and T-1.10. The table, its columns,
and its primary key match the spec now.

## 5. Account-scoped tables without an `[A]` marker

`equity_snapshot`, `session_state`, and `breaker_state` declare `account_id` themselves, as part of their
primary keys, and carry no `[A]` marker. The schema test accepts that. No foreign key to `account` is added
for them, because the spec gives none. Question for the owner's reviewer: should these three reference
`account(id)`?

## 6. Local database

`make db-up` starts a throwaway PostgreSQL 16 under `build/pgdata` on port 55432. It listens on localhost
only and never runs as a system service. CI uses a `postgres:16` service container instead. Integration
tests create and drop their own database for each test run.
