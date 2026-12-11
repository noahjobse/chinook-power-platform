# `grafana/` — Dashboards

Grafana is the charting engine for both the ops/analytics view and the panels the
[`frontend/`](../frontend/) embeds. Everything here is provisioned as code: Grafana loads the data
source and dashboards from these files at startup, nothing is click-configured.

| Dashboard | URL (local) | What it answers |
|---|---|---|
| **Historical margin** | http://localhost:3000/d/chinook-margin | Revenue, wholesale cost and gross margin per month, rate plan, segment and site (query #5) |
| **Exposure** | http://localhost:3000/d/chinook-exposure | How much volume carries wholesale-price risk (fixed plans), the fixed book's break-even price, a margin-vs-price what-if curve, and the hourly load shape |

Both use an **assumed flat wholesale price** (default $50/MWh, as in query #5), because the AESO pool
price is not ingested yet. The margin dashboard lets you pick the price.

## Run it

From the repo root, after `make db-migrate` and `make load SITES=700 YEARS=1`:

```bash
make grafana-setup   # view #7, dashboard objects, read-only Grafana login (rerun after any `make load`)
make grafana         # Grafana 13.2.4 on http://localhost:3000 (view without login; admin/admin to edit)
```

Port and passwords come from `.env` (`GRAFANA_PORT`, `GRAFANA_ADMIN_PASSWORD`, `GRAFANA_DB_PASSWORD`).

## Layout

| Path | What it is |
|---|---|
| `provisioning/datasources/chinook-postgres.yaml` | The Postgres data source (uid `chinook-pg`), logging in as `grafana_reader` |
| `provisioning/dashboards/chinook.yaml` | Tells Grafana to load every JSON in `dashboards/` into the "Chinook Power" folder |
| `dashboards/margin.json`, `dashboards/exposure.json` | The two dashboards (classic dashboard JSON) |
| `sql/dashboard_objects.sql` | `mv_site_month_usage`, `mv_plan_hour_usage`, `dash_margin_detail(p)`, `dash_margin_site_month(p)` |
| `sql/grafana_reader.sql` | The read-only login Grafana uses (psql script) |
| `tests/` | Checks the objects reproduce query #5 at any price, and that every panel query runs read-only |

## How the numbers are computed

Query #5 scans all ~6.1M readings (~3 s), and a dashboard re-runs every panel's SQL on each load, so
the dashboards read a pre-aggregate instead. `mv_site_month_usage` sums consumption per site, month
and rate plan (independent of price). `dash_margin_detail(p)` applies wholesale price `p` with #5's
revenue model (fixed: `price_per_mwh`; floating: `clamp(p + adder, floor, cap)`). With one flat price,
this gives exactly #5's numbers (`tests/test_dashboard_objects.py` checks it at five prices) in
~10 ms. Background and rejected options: [`docs/decisions.md`](../docs/decisions.md) D18.

The materialized views are snapshots: after reloading data, rerun `make grafana-setup`.

## Editing a dashboard

Edit the JSON in `dashboards/` (Grafana picks up changes within 30 s). Saving from the UI is
disabled for provisioned dashboards. To prototype in the UI, save a copy, export the copy's JSON,
and paste the changed panels back into the file. Run `make test` afterwards.
