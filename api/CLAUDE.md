# api/ — conventions

Thin FastAPI over the DB, feeding the frontend's accessible native components. Owner: **shared**. STUB.

## Rules
- Consequential endpoint/query code is hand-written; Claude Code scaffolds + writes the tests.
- This exists for what embedded Grafana can't make accessible (tables, summaries, current exposure) —
  keep it thin; charts stay in Grafana.
- Read-only over the database contract; don't reach around the schema.
- Money/volumes serialized as strings or exact decimals, never lossy floats.

See root `CLAUDE.md` and `../docs/decisions.md` (D9).
**Self-maintaining:** update this file automatically whenever an `api/` convention changes.
