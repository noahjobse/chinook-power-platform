# Phase 4 team briefs

Due **Mon Dec 7, 11:59 PM**. This comes first; Activity 4 is due Wed Dec 9.

## Design (decided)
- **Warehouse:** star schema in a `warehouse` schema. Grain: **one row per site per day**.
  Measures: consumption MWh, revenue, wholesale cost, gross margin (`NUMERIC`).
  At least three dimensions, e.g. date (day, month, year), site, segment, rate plan.
- **ETL:** plain SQL from the operational tables, truncate and reload, same counts when run twice.
- **Margin rules:** reuse `Phase2_Implementation/Query_Portfolio/05_gross_margin_per_site_month.sql`
  (constant $50/MWh wholesale price; say so in the report). Attribute readings to days in UTC, as
  the dashboards do.
- **BI:** Python Plotly.
- **Cloud:** Neon free tier, warehouse schema only. The source tables stay local, so ETL runs
  locally and the finished schema is copied up with `pg_dump -n warehouse`. Measure its size before
  uploading (free limit 0.5 GB).

## Who does what
| By | Who | What | Folder |
|---|---|---|---|
| Sat Dec 5 | Altesse | Warehouse DDL (keys, hierarchies), grain statement, diagram | `Warehouse_Schema/` |
| Sun noon | Melody | ETL SQL, transformation log (wrong, did, checked), row counts source to fact, two runs | `ETL/` |
| Sun evening | Altesse | 3+ Plotly visuals with KPIs, what each shows and the decision it supports, 2+ recommendations with numbers | `Analytics_Dashboard/` |
| Sun evening | Noah | Neon deploy, check query + baseline, size and compute, one performance note, architecture diagram (incl. backups) | `Cloud_Deployment/` |
| Sun night | Noah | Restore drill with pgAdmin: back up, break, restore, match baseline, RTO/RPO log | `Cloud_Deployment/` |
| Mon | Melody (lead), all | 3-5 page report, contribution table | `Technical_Report/` |

Dependency: Noah's cloud work needs the warehouse and ETL first.
