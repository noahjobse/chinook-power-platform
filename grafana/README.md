# `grafana/` — Dashboards (STUB)

Grafana is the charting engine for both the ops/analytics view and the panels the
[`frontend/`](../frontend/) embeds. It connects to Postgres (and later the warehouse) as a data
source and serves:
- the **live exposure** monitor (hourly price vs 30-day average), and
- the **historical margin** dashboards.

`provisioning/` will hold data-source + dashboard definitions as code (so dashboards are
version-controlled, not click-configured). Nothing here yet.
