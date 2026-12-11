# `transform/` — Warehouse dimensional models (STUB)

Owner: **Altesse**.

Planned scope (per proposal):
- A **dbt-managed star schema** in Google BigQuery.
- **Type-2 slowly changing dimensions** on contracts and rate plans, enabling point-in-time
  correct margin analysis as pricing changes over time.
- The hourly rollup boundary between ClickHouse (30 days, minute grain) and BigQuery (5 years,
  hourly grain).
- **Grafana dashboards** over both live exposure and historical margin.

Contract with `db/`: the operational entities here are the source dimensions; contract/rate-plan
history is materialized as Type-2 SCDs in the warehouse (the operational store keeps only current
+ effective dates, deliberately).

Nothing here yet. The Phase 4 warehouse lives in [`../Phase4_Analytics_Cloud/`](../Phase4_Analytics_Cloud/) (decision D21).
