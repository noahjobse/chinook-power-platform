# ingestion/ — conventions

AESO batch + scheduled micro-batch (PySpark) ingestion. Owner: **Melody (ClippyCat)**. STUB.

## Rules
- Consequential pipeline code is hand-written; Claude Code scaffolds + writes the tests.
- Money/volumes stay `NUMERIC`. Don't invent new grains for interval data without a decision entry.
- Real Alberta Internal Load from here calibrates the synthetic generator (`db/synthetic/`) — keep
  the segment-profile contract stable or update both sides together.
- The scheduled micro-batch lands in the Postgres live layer; an hourly rollup carries it to the
  BigQuery warehouse. (No Kafka/ClickHouse in the revised stack, see decisions.md D13.)

See root `CLAUDE.md` and `../docs/decisions.md`.
**Self-maintaining:** update this file automatically whenever an `ingestion/` convention changes.
