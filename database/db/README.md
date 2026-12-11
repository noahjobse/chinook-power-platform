# `db/` — Operational PostgreSQL

The 3NF operational store: slowly-changing master data (customers, sites, meters, contracts,
rate plans), the live interval layer, plus a partitioned interval **fact** table (`meter_reading`)
that gives the Postgres-vs-BigQuery performance study a real PostgreSQL subject.

## Layout

```
db/
  migrations/   dbmate migrations (up/down). The source of truth for schema.
  schema.sql    auto-generated consolidated schema (dbmate writes this; do not hand-edit)
  seed/         reference / lookup seed data
  synthetic/    synthetic customer + interval data generator (Python)
  tests/        pytest: schema shape, constraint behavior, generator invariants
```

## Working with migrations

```bash
make db-new name=add_something   # scaffold a new migration
make db-migrate                  # apply pending, regenerate schema.sql
make db-rollback                 # undo the last migration
make db-status                   # what's applied / pending
make db-reset                    # nuke the volume and rebuild from scratch
```

Each migration has `-- migrate:up` and `-- migrate:down` sections. `db/schema.sql` is the
always-current textual schema graders/reviewers can read; it is regenerated on every migrate.

## Model at a glance

- `customer` 1--* `site` *--1 `segment`
- `site` 1--* `meter`
- `contract` ties a `customer` + `site` to a `rate_plan` for a term
- `rate_plan` is a supertype specialized into `fixed_rate_plan` / `floating_rate_plan`
  (class-table inheritance; disjointness enforced by a composite `(rate_plan_id, plan_type)` FK)
- `meter_reading` (fact): hourly consumption per meter, `PARTITION BY RANGE (reading_ts)` monthly

See [`../docs/erd.md`](../docs/erd.md) and [`../docs/normalization-rationale.md`](../docs/normalization-rationale.md).
