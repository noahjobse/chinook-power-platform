# Query portfolio

Ten analytical queries over the Chinook Power operational database, covering the rubric's
required range: complex joins and nested queries, aggregations and grouping, views, triggers,
stored procedures and transactions, and business insights.

Each file is a stub: a header stating the business question, the tables/columns in play, a
technique hint, and the rubric category. **The SQL is hand-written by Noah** (learning project,
per the repo `CLAUDE.md`). Run them with `make psql` against a loaded database.

| # | File | Question | Rubric category |
|---|---|---|---|
| 1 | `01_monthly_consumption_by_segment.sql` | Total consumption per month per customer segment | Aggregation + grouping |
| 2 | `02_top10_sites_by_annual_consumption.sql` | The 10 highest-consuming sites in a year | Business insight / KPI (window rank) |
| 3 | `03_contracts_no_readings_30d.sql` | Active contracts whose sites logged no readings in the last 30 days | Nested / anti-join |
| 4 | `04_customers_above_p90_consumption.sql` | Customers above the 90th percentile of total consumption | Subquery + window |
| 5 | `05_gross_margin_per_site_month.sql` | Gross margin per site per month (the signature query) | Complex multi-join + insight |
| 6 | `06_fixed_vs_floating_exposure.sql` | Consumption + revenue split by fixed vs floating plan | Conditional aggregation |
| 7 | `07_view_active_contract_site.sql` | A reusable view: each site's current active contract + plan | Views |
| 8 | `08_trigger_contract_status_audit.sql` | A trigger logging every contract status change to an audit table | Triggers |
| 9 | `09_proc_sign_contract_txn.sql` | A stored procedure that signs a contract + its site links atomically | Stored procedure + transaction |
| 10 | `10_rolling_7d_avg_by_segment.sql` | Rolling 7-day average consumption per segment | Window / trend |

## Schema recap (what you are joining)

- `segment` -- RES / SML_COMM lookup
- `customer` (+ `customer_type`) -> `residential_customer` / `commercial_customer` subtypes
- `site` (FK customer, segment) -> `meter` (one per site)
- `rate_plan` (+ `fixed_rate_plan` / `floating_rate_plan` subtypes)
- `contract` (FK rate_plan) -- no site link; sites attach via `contract_site`
- `contract_site` (M:N junction: contract_id, site_id, start_date, end_date)
- `meter_reading` (partitioned fact: meter_id, reading_ts, consumption_mwh)

Join path to reach a customer from a reading:
`meter_reading -> meter -> site -> customer`. To reach a contract's plan for a site:
`site -> contract_site -> contract -> rate_plan (-> fixed/floating)`.
