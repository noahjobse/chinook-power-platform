# transform/ — conventions

dbt star schema + Type-2 SCDs in BigQuery. Owner: **Altesse**. STUB.

## Rules
- Consequential dbt models are hand-written; Claude Code scaffolds + writes the tests (dbt tests).
- **Type-2 SCDs live here, not in the operational DB** — `db/` keeps only current + effective dates.
- Grain: warehouse holds 5 years hourly; ClickHouse holds 30 days at minute grain.
- The operational entities in `db/` are the source dimensions; don't duplicate their logic, model over them.

See root `CLAUDE.md` and `../docs/decisions.md`.
**Self-maintaining:** update this file automatically whenever a `transform/` convention changes.
