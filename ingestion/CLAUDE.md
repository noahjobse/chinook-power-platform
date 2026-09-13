# ingestion/ — conventions

AESO batch (Spark) + streaming (Kafka/Aiven) ingestion. Owner: **Melody (ClippyCat)**. STUB.

## Rules
- Consequential pipeline code is hand-written; Claude Code scaffolds + writes the tests.
- Money/volumes stay `NUMERIC`. Don't invent new grains for interval data without a decision entry.
- Real Alberta Internal Load from here calibrates the synthetic generator (`db/synthetic/`) — keep
  the segment-profile contract stable or update both sides together.
- Streaming lands in ClickHouse at minute grain; the hourly rollup is the boundary to the warehouse.

See root `CLAUDE.md` and `../docs/decisions.md`.
**Self-maintaining:** update this file automatically whenever an `ingestion/` convention changes.
