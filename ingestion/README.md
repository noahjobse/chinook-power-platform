# `ingestion/` — AESO market data ingestion (STUB)

Owner: **Melody (GitHub: ClippyCat)**.

Planned scope (revised stack, see [`../docs/decisions.md`](../docs/decisions.md) D13):
- **Batch:** PySpark (Databricks Free Edition / Colab) backfilling five years of AESO market data
  (pool price, System Marginal Price, Alberta Internal Load, metered volumes, generation assets)
  and Environment and Climate Change Canada temperature records.
- **Near-real-time:** a **scheduled PySpark micro-batch** polling the AESO public API and writing
  to the PostgreSQL live layer (replaces the old Kafka -> ClickHouse streaming path; AESO publishes
  on a fixed cadence, so scheduled polling is equivalent).
- **Hourly rollup:** PostgreSQL live layer -> BigQuery warehouse.
- **Hourly-vs-30-day comparison:** the variable-rate mispricing view (grounded in the real
  Home Assistant AESO feed).

Contract with `db/`: real Alberta Internal Load will calibrate the synthetic generator's segment
profiles (currently synthetic). Interval consumption also lands in the operational `meter_reading`
fact table (the PostgreSQL arm of the Postgres-vs-BigQuery benchmark).

Nothing here yet.
