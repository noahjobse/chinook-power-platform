# `ingestion/` — AESO market data ingestion (STUB)

Owner: **Melody (GitHub: ClippyCat)**.

Planned scope (per proposal):
- **Batch:** Apache Spark pipelines backfilling five years of AESO market data (pool price,
  System Marginal Price, Alberta Internal Load, metered volumes, generation assets) and
  Environment and Climate Change Canada temperature records.
- **Streaming:** a polling service publishing to Apache Kafka (managed by Aiven), consumed into
  ClickHouse at minute resolution, with an hourly rollup into the warehouse.
- **Hourly-vs-30-day comparison:** the variable-rate mispricing view (grounded in the real
  Home Assistant AESO feed).

Contract with `db/`: real Alberta Internal Load will calibrate the synthetic generator's segment
profiles (currently synthetic). Interval consumption may also land in the operational
`meter_reading` fact table for the PostgreSQL benchmark arm.

Nothing here yet.
