# Transformation log (owner: Melody)

[`02_etl.sql`](02_etl.sql) loads the star schema in [`../Warehouse_Schema/01_warehouse.sql`](../Warehouse_Schema/01_warehouse.sql)
from the operational tables in `public`. It is plain SQL, a full truncate-and-reload inside one
transaction, so a failed run changes nothing and a second run gives identical rows and keys.

Measured on 2026-12-07 against PostgreSQL 16.15 (local), with the Phase 2 data set:
`make load SITES=700 YEARS=1` (700 sites, calendar year 2025, seed 42).

## Run it

    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f Warehouse_Schema/01_warehouse.sql   # first time, or to rebuild
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f ETL/02_etl.sql                      # each load; prints the counts below
    psql "$DATABASE_URL" -f Warehouse_Schema/warehouse_checks.sql                  # acceptance test

## Transformations

Each row matches a `T` number in the comments of `02_etl.sql`.

| # | What was wrong | What we did | How we checked |
|---|---|---|---|
| T1 | Readings are `timestamptz`. `reading_ts::date` takes the day from the **session** time zone, so a reading near midnight lands on a different day on different machines. With the session set to `America/Edmonton`, **1,621,900 of 6,132,000 readings (26%)** fall on a different day than in UTC. | Pinned the session to UTC (`SET TIME ZONE 'UTC'`), and wrote every day as `(reading_ts AT TIME ZONE 'UTC')::date`, matching query #5 and the Phase 2 dashboards. | Probe query counted the 1,621,900 shifted readings. Reconciliation with query #5 (in `warehouse_checks.sql`, run in UTC): **0** site-months differ in either direction. |
| T2 | `segment` uses a text natural key (`segment_code`). | Copied to `dim_segment` as is; added an identity surrogate key and kept `segment_code` UNIQUE for lookups. | `dim_segment` = 2 rows = `segment`. |
| T3 | A rate plan's terms are split over three tables: `rate_plan` plus `fixed_rate_plan` *or* `floating_rate_plan`. Pricing a reading needed two LEFT JOINs and a CASE every time. | Flattened into one `dim_rate_plan` row per plan (LEFT JOIN both subtypes). The schema's CHECK makes sure a FIXED row has only a price and a FLOATING row has an adder. | 5 rows = `rate_plan` (3 fixed + 2 floating). The CHECK accepted every row. |
| T4 | Customer name and type are on `customer`, not on `site`, so slicing margin by customer type took an extra join. | Denormalized `legal_name` and `customer_type` onto `dim_site` (Type 1, current values). | `dim_site` = 700 rows = `site` (374 distinct customers: 493 residential sites, 207 commercial sites). |
| T5 | There is no calendar table, so there's no month, quarter, weekday or season to group by. | Generated `dim_date` with `generate_series` from the first to the last UTC reading day, with day → month → quarter → year, ISO weekday and week, and season. Key is `YYYYMMDD`. | 365 rows for 2025, no gaps (check "dim_date covers every fact day with no gaps" = `t`). The schema's CHECK confirms every `date_key` matches its `full_date`. |
| T6 | Readings are **hourly per meter**; the grain is **one row per site per UTC day**. | Joined meter → site and grouped by site and UTC day: `count(*)` into `reading_count`, `sum(consumption_mwh)`. | 6,132,000 readings → 255,500 rows = 700 sites × 365 days. `sum(reading_count)` = 6,132,000 (each reading counted once). Every row has 24 readings. Total MWh equals the source exactly (28,930.166159). |
| T7 | The plan that priced a reading isn't on the reading. It's on the `contract_site` period covering the reading's date, then `contract.rate_plan_id`. A reading outside every period would earn nothing. | Joined each reading to the period with `start_date <= UTC day < end_date` (open-ended if `end_date` is NULL), as query #5 does. Uncovered readings are left out, and the report counts them (step 2). | All 6,132,000 readings were covered (0 left out). The fact's primary key `(date_key, site_key)` would reject a site-day priced by two plans; none were. |
| T8 | Revenue depends on plan type, and `Float +8` has **no collar** (floor and cap are NULL). Rounding each day to cents would drift from query #5's monthly totals. | Billed rate: FIXED = `price_per_mwh`; FLOATING = `LEAST(cap, GREATEST(floor, 50.00 + adder))`. PostgreSQL's LEAST/GREATEST skip NULLs, so an uncollared plan bills `50 + adder`. Money is kept at 8 decimal places (no per-day rounding). `gross_margin` is computed as `revenue − wholesale_cost`. | `revenue` is `NOT NULL`, and the insert succeeded, so no NULL rates got through. The CHECK `gross_margin = revenue − wholesale_cost` held on all rows. Monthly sums round to query #5 exactly (0 / 0). Totals match the dashboard KPIs: revenue $1,602,769.30, margin $156,261.00. |

Source data checked for problems we did *not* find (so no step handles them): 0 NULL or zero
readings, 0 duplicate `(meter_id, reading_ts)`, 0 readings without a meter, 0 sites with more than
one meter.

## Row counts, source to fact

Printed by `02_etl.sql` on every run. Run 1 started with an empty warehouse; run 2 reloaded over it.

| Step | Stage | Run 1 | Run 2 |
|---|---|---|---|
| 1 | `meter_reading` rows (source, hourly per meter) | 6,132,000 | 6,132,000 |
| 2 | readings covered by a `contract_site` period (T7) | 6,132,000 | 6,132,000 |
| 3 | distinct covered site-days (T6) | 255,500 | 255,500 |
| 4 | `fact_site_day` rows loaded | 255,500 | 255,500 |
| 5 | `sum(reading_count)` in the fact | 6,132,000 | 6,132,000 |
| 6 | `dim_site` (source `site`: 700) | 700 | 700 |
| 7 | `dim_segment` (source `segment`: 2) | 2 | 2 |
| 8 | `dim_rate_plan` (source `rate_plan`: 5) | 5 | 5 |
| 9 | `dim_date` (generated days) | 365 | 365 |
| | Run time | 17 s | 14 s |

**Run fingerprint**, identical on both runs:

| Total MWh | Revenue | Wholesale cost | Gross margin | MD5 of every fact row's keys and margin |
|---|---|---|---|---|
| 28,930.166159 | $1,602,769.30 | $1,446,508.31 | $156,261.00 | `b2520ed9bcd9310a91d924a0c2498acc` |

The MD5 covers each row's `date_key`, `site_key`, `rate_plan_key` and `gross_margin` in key
order. Matching hashes mean the second run produced the same rows *and* the same surrogate keys
(`TRUNCATE … RESTART IDENTITY`).

## Acceptance checks (`warehouse_checks.sql`, after run 2)

| Check | Result |
|---|---|
| one fact row per covered site-day | `t` |
| every covered reading counted once | `t` |
| total consumption equals source | `t` |
| every site and segment and plan in its dimension | `t` |
| dim_date covers every fact day with no gaps | `t` |
| reconciliation with query #5: rows only in warehouse / only in #5 | 0 / 0 |
| warehouse size | 31 MB (Neon free limit 0.5 GB) |
