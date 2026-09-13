# db/ — conventions

Operational PostgreSQL (3NF master data + partitioned interval fact). Owner: **Noah**.
This is the only fully-built layer. See `README.md`, `../docs/erd.md`, `../docs/normalization-rationale.md`.

## Rules
- **Schema changes go through dbmate migrations only** (`make db-new name=...`). Never hand-edit
  `schema.sql` — it is regenerated on `make db-migrate` (and written by the container as root).
- Every migration has `-- migrate:up` and `-- migrate:down`.
- **Money + volumes are `NUMERIC`, never float** (`*_per_mwh`, `consumption_mwh`).
- Supertype/subtype (`rate_plan` → `fixed_rate_plan`/`floating_rate_plan`) uses the composite
  `(rate_plan_id, plan_type)` FK for disjointness. Keep that pattern if you add plan types.
- `meter_reading` is partitioned monthly by `reading_ts` (window 2021–2027). Extend the range in a
  new migration, never by editing an applied one.
- Don't store derivable columns (e.g. no `customer_id` on `contract`; reach it via `site`).
- **Tests are Claude Code's job** (`db/tests/`), consequential schema/generator code is hand-written.
- Generator is scale-parameterized: `make load SITES=.. YEARS=..` (full scale is for the VM).

**Self-maintaining:** update this file automatically whenever a `db/` convention or fact changes.
