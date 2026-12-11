# Warehouse schema

_Owner: Altesse._ A star schema in the PostgreSQL schema `warehouse`, built by
[`01_warehouse.sql`](01_warehouse.sql), loaded by [`../ETL/02_etl.sql`](../ETL/02_etl.sql), and checked by
[`warehouse_checks.sql`](warehouse_checks.sql). Decision: D21 in [`docs/decisions.md`](../../docs/decisions.md).

## Grain

> **One row in `fact_site_day` per site per UTC calendar day** on which the site was covered by a
> contract and had at least one meter reading.

At the Phase 2 scale (700 sites, 2025) that is **255,500 rows** (700 × 365; every day has all 24
hourly readings). The warehouse takes **33 MB** in all, well under Neon's 0.5 GB free limit.

## Diagram

```mermaid
erDiagram
    dim_date      ||--o{ fact_site_day : "date_key"
    dim_site      ||--o{ fact_site_day : "site_key"
    dim_segment   ||--o{ fact_site_day : "segment_key"
    dim_rate_plan ||--o{ fact_site_day : "rate_plan_key"

    fact_site_day {
      integer  date_key PK "FK dim_date"
      integer  site_key PK "FK dim_site"
      integer  segment_key FK
      integer  rate_plan_key FK
      smallint reading_count "hours of data, 24 = full day"
      numeric  consumption_mwh
      numeric  revenue
      numeric  wholesale_cost
      numeric  gross_margin "= revenue - wholesale_cost"
    }
    dim_date {
      integer  date_key PK "YYYYMMDD"
      date     full_date UK
      smallint day_of_month
      smallint day_of_week "ISO, 1 = Monday"
      text     day_name
      boolean  is_weekend
      smallint iso_week
      smallint month
      text     month_name
      smallint quarter
      smallint year
      text     season
    }
    dim_site {
      integer site_key PK
      bigint  site_id UK "natural key"
      text    city
      text    province
      text    postal_code
      text    site_status
      bigint  customer_id
      text    customer_name
      text    customer_type
    }
    dim_segment {
      integer segment_key PK
      text    segment_code UK
      text    segment_description
    }
    dim_rate_plan {
      integer rate_plan_key PK
      bigint  rate_plan_id UK "natural key"
      text    plan_name
      text    plan_type "FIXED or FLOATING"
      numeric price_per_mwh "FIXED"
      numeric adder_per_mwh "FLOATING"
      numeric floor_per_mwh "FLOATING"
      numeric cap_per_mwh "FLOATING"
    }
```

## Dimensions and hierarchies

| Dimension | One row per | Hierarchy (drill path) | Source |
|---|---|---|---|
| `dim_date` | calendar day | day → month → quarter → year; day → ISO week; season | generated for the fact's date range |
| `dim_site` | site | site → city → province; site → customer → customer type | `site` ⨝ `customer` |
| `dim_segment` | segment | segment (RES, SML_COMM) | `segment` |
| `dim_rate_plan` | rate plan | rate plan → plan type (FIXED / FLOATING) | `rate_plan` ⟕ `fixed_rate_plan` ⟕ `floating_rate_plan` |

## Measures

| Measure | Type | Rule | Additive? |
|---|---|---|---|
| `consumption_mwh` | `numeric(14,6)` | sum of the site's hourly readings that day | yes |
| `revenue` | `numeric(18,8)` | Σ consumption × billed rate. FIXED: `price_per_mwh`; FLOATING: `clamp(50 + adder, floor, cap)` | yes |
| `wholesale_cost` | `numeric(18,8)` | Σ consumption × **$50.00/MWh** (constant; AESO pool price not ingested) | yes |
| `gross_margin` | `numeric(18,8)` | revenue − wholesale cost (enforced by a CHECK) | yes |
| `reading_count` | `smallint` | hourly readings behind the row (1–24) | yes; data-completeness check |

The rules are query #5's (`Phase2_Implementation/Query_Portfolio/05_gross_margin_per_site_month.sql`).
Margin % and margin per MWh are ratios, so compute them from the sums (`SUM(gross_margin) / SUM(revenue)`),
never by averaging daily ratios.

## Design choices

- **Star, not snowflake.** Customer and location sit on `dim_site`, so a margin-by-customer-type or
  by-city query is one join. Segment and rate plan are separate dimensions because they are what the
  business slices by most, and each is shared by hundreds of sites.
- **Rate plan and segment are attributes of the fact row, not the key.** A contract period starts and
  ends on whole dates, so a site has one plan per day; the primary key `(date_key, site_key)` enforces
  the grain on its own. If a site changes plan, its days before and after point at different plans.
- **Surrogate keys** on site, segment and rate plan (identity columns), natural keys kept as UNIQUE
  columns for lookups. `date_key` is a readable `YYYYMMDD` integer, checked against `full_date`.
- **Eight decimal places on money measures**, so summing 30 days and rounding gives exactly query #5's
  monthly figures. Rounding each day to cents would drift by cents per month.
- **Type 1 dimensions** (current values, truncate and reload). History is not needed for one year of data.
- **UTC days**, as query #5 and the Phase 2 dashboards use, so the numbers reconcile.

## Loading notes for the ETL

- Load order: dimensions first, then the fact. To reload, truncate all five tables in one statement
  with `RESTART IDENTITY` so surrogate keys are the same on every run:
  `TRUNCATE warehouse.fact_site_day, warehouse.dim_date, warehouse.dim_site, warehouse.dim_segment, warehouse.dim_rate_plan RESTART IDENTITY;`
- Surrogate keys are `GENERATED ALWAYS`: insert without them, then look them up by natural key
  (`site_id`, `segment_code`, `rate_plan_id`) when loading the fact.
- Attribute each reading to the `contract_site` period containing its UTC date
  (`(reading_ts AT TIME ZONE 'UTC')::date >= start_date AND (end_date IS NULL OR … < end_date)`), as query #5 does.
- `dim_date` has no source table: generate it with `generate_series` over the readings' first to last UTC day.
- After loading, run `warehouse_checks.sql`. Every check should be `t`, and the reconciliation with
  query #5 should show 0 and 0.

## Rebuild

    psql "$DATABASE_URL" -f Warehouse_Schema/01_warehouse.sql   # drops and recreates the tables
    psql "$DATABASE_URL" -f ETL/02_etl.sql
    psql "$DATABASE_URL" -f Warehouse_Schema/warehouse_checks.sql
