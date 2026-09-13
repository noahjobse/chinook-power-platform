# orchestration/ — conventions

Dagster assets: backfills, hourly rollups, dbt runs as one dependency graph. Owner: **Melody (ClippyCat)**. STUB.

## Rules
- Consequential asset/graph code is hand-written; Claude Code scaffolds + writes the tests.
- Orchestration coordinates the other layers; it owns schedules, not business logic.
- Keep asset boundaries aligned to the layers (ingestion → warehouse rollup → dbt).

See root `CLAUDE.md` and `../docs/decisions.md`.
**Self-maintaining:** update this file automatically whenever an `orchestration/` convention changes.
