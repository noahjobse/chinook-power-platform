# Phase 4 technical report: analytics and cloud administration

**Chinook Power, Group 5:** Noah Jobse, Melody Shih, Altesse Imena
**Course:** DBAD4000 Advanced Database · **Due:** Wednesday, December 9, 2026

## 1. Tools and setup

| Item | Choice |
|---|---|
| Operational database | PostgreSQL 16 (Docker `postgres:16`; ETL test run on PostgreSQL 16.15) |
| Source data | Synthetic Phase 2 data set: 700 sites, hourly meter readings for all of 2025 (6,132,000 rows), loaded with `make load SITES=700 YEARS=1` |
| Warehouse | Star schema in the PostgreSQL schema `warehouse` (decisions D21, D22) |
| ETL | Plain SQL (`ETL/02_etl.sql`): full truncate-and-reload in one transaction |
| BI tool | Python Plotly 7.2 with psycopg 3.3; interactive HTML page plus PNG screenshots |
| Cloud | Neon, free plan, region AWS US West 2 (Oregon), PostgreSQL 18.7 |
| Backups | pgAdmin backup (custom format) of the Neon database, kept on a team member's laptop outside the repository (`neondb_backup.backup`, 4.4 MB) |

The operational tables stay on our machines. Only the finished `warehouse` schema goes to Neon,
copied with `pg_dump -n warehouse`. This keeps the cloud copy small (31 MB) and keeps customer
master data out of the cloud.

## 2. Data warehouse

### 2.1 Schema

One fact table and four dimensions (diagram: `Warehouse_Schema/README.md`; DDL:
`Warehouse_Schema/01_warehouse.sql`).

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

| Table | Key | Hierarchy |
|---|---|---|
| `fact_site_day` | PK `(date_key, site_key)`; FKs to all four dimensions | n/a |
| `dim_date` | `date_key` (YYYYMMDD) | day → month → quarter → year; day → ISO week; season |
| `dim_site` | `site_key` (surrogate), `site_id` unique | site → city → province; site → customer → customer type |
| `dim_segment` | `segment_key`, `segment_code` unique | segment (residential, small commercial) |
| `dim_rate_plan` | `rate_plan_key`, `rate_plan_id` unique | rate plan → plan type (fixed, floating) |

### 2.2 Grain

> **One row in `fact_site_day` is one site on one UTC calendar day** on which the site was covered
> by a contract and had at least one meter reading.

Measures are consumption (MWh), revenue, wholesale cost and gross margin, all `NUMERIC`, plus
`reading_count` (hours of data behind the row). Margin follows query #5 from Phase 2: fixed plans
bill their price per MWh; floating plans bill the wholesale price plus an adder, inside an optional
floor and cap. **Wholesale is a constant $50/MWh**, because the AESO pool price is not ingested.
All revenue and margin figures in this report rest on that assumption.

### 2.3 ETL summary

The ETL applies eight transformations. The full log is `ETL/transformation_log.md`, with what was
wrong, what we did and how we checked each one.

| # | Transformation | Check |
|---|---|---|
| T1 | Force UTC days. Without it, 1,621,900 readings (26%) move to a different day on an Edmonton-time session. | 0 differences against query #5 |
| T2–T4 | Build the segment, rate-plan (flattened from three tables) and site (customer denormalized in) dimensions | dimension rows = source rows (2, 5, 700) |
| T5 | Generate the calendar dimension | 365 days, no gaps |
| T6 | Roll hourly meter readings up to site-days | 6,132,000 readings → 255,500 rows; MWh equal to source |
| T7 | Attach each reading to its contract period and plan | 0 readings left out; no site-day with two plans |
| T8 | Price by plan type, keep 8 decimal places, margin = revenue − cost | CHECK holds on every row; monthly sums equal query #5 |

**Row counts, source to fact** (two consecutive runs):

| Stage | Run 1 | Run 2 |
|---|---|---|
| Source `meter_reading` rows | 6,132,000 | 6,132,000 |
| Readings covered by a contract | 6,132,000 | 6,132,000 |
| `fact_site_day` rows | 255,500 | 255,500 |
| Dimensions: date / site / segment / rate plan | 365 / 700 / 2 / 5 | 365 / 700 / 2 / 5 |

Both runs produced the same totals (revenue $1,602,769.30, margin $156,261.00) and the same MD5
hash over every fact row's keys and margin, so the reload is repeatable down to the surrogate keys.
All five acceptance checks in `Warehouse_Schema/warehouse_checks.sql` returned true.

## 3. Analytics dashboard

The dashboard (`Analytics_Dashboard/dashboard.py`) reads only the `warehouse` schema, from either the local database or Neon. The headline KPIs for 2025 are: revenue **$1,602,769**, wholesale cost
**$1,446,508**, gross margin **$156,261**, margin **9.7%**, volume **28,930 MWh**.

![KPIs](../Analytics_Dashboard/screenshots/kpis.png)

### 3.1 Margin per MWh by rate plan

![margin per MWh by rate plan](../Analytics_Dashboard/screenshots/margin_by_plan.png)

Shows what each plan earns on every MWh it sells. *Fixed 45* is the only plan that loses money:
−$5.00/MWh, −$28,467 across 152 sites. *Fixed 52* clears cost by only $2.00/MWh. The floating
plans earn their adder (+$8, +$12). **Decision supported:** which plans to reprice, retire or stop
selling.

### 3.2 Monthly gross margin by plan type

![monthly margin by plan type](../Analytics_Dashboard/screenshots/monthly_margin.png)

Stacked fixed versus floating margin by month. Floating plans carry 46.7% of the volume but earn
85.5% of the margin. Margin peaks in December–January and is lowest in June. **Decision
supported:** which plan type to promote, and when cash flow is strongest.

### 3.3 Average daily consumption by weekday and month

![weekday by month heatmap](../Analytics_Dashboard/screenshots/weekday_heatmap.png)

Average consumption per site per day, for each weekday and month, by segment. This drills down the date hierarchy. Small-commercial sites use about half as much at weekends; homes use slightly
more. 32.1% of the year's energy is used in December–February. **Decision supported:** how much
winter volume to hedge, and when to schedule meter work (summer weekends).

### 3.4 Margin per MWh by segment and plan type

![margin per MWh by segment and plan type](../Analytics_Dashboard/screenshots/segment_plan.png)

A floating MWh earns about six times a fixed MWh in both segments ($9.69–9.97 against
$1.31–1.54). Small-commercial floating sites (67 of them) earn $101,221, 65% of all margin.
**Decision supported:** which customers to target for plan conversion.

### 3.5 Recommendations

1. **Reprice or retire Fixed 45.** It sells at $45/MWh against a $50 cost and lost $28,467 on
   5,693 MWh in 2025. Moving its 152 sites to Fixed 52 terms at renewal adds about **$39,853** a
   year, 25% more than the portfolio's current $156,261.
2. **Convert small-commercial fixed sites to floating.** These sites earn $1.54/MWh on fixed plans
   and $9.97/MWh on floating plans. Each of the 68 fixed small-commercial sites converted is worth
   about **$1,270** a year ($8.43 × 151 MWh), or about $86,000 if all of them convert.
3. **Hedge the fixed book's winter volume.** Fixed plans sell 4,953 MWh in December–February for
   $7,272 of margin. Every $10/MWh the winter pool price rises above $50 costs about **$49,527**,
   nearly seven times that margin.

## 4. Cloud deployment and restore drill

### 4.1 Deployment

We created a Neon free-plan project in AWS US West 2 (Oregon). `Cloud_Deployment/load_to_neon.sh` rebuilds the warehouse on the local PostgreSQL (schema, ETL, acceptance checks), then runs `pg_dump -n warehouse --no-owner --no-privileges` and pipes it into `psql` on Neon. The connection string is read from a hidden prompt or an environment variable, so it is never written to a file or a command line. The script then runs the check query on Neon and prints the database size.

| Neon figure (from the console) | Value |
|---|---|
| Database size | 39 MB (Neon console); 31 MB measured locally before upload |
| Compute used | 0.25 to 2 CU autoscaling (free plan), scale to zero when idle |
| Performance observation | A warm `count(*)` on `fact_site_day` (255,500 rows) took about 60 ms from Calgary to Oregon. The compute had suspended and restarted before the drill ("Started 4 minutes ago" in the console), so the first connection after idle pays a cold-start delay; we did not time it. |

### 4.2 Architecture

```mermaid
flowchart LR
  subgraph Local["Local machine (Docker)"]
    G["Synthetic generator<br/>make load"] --> O[("Operational PostgreSQL 16<br/>site, contract, meter_reading")]
    O --> E["SQL ETL<br/>02_etl.sql, one transaction"]
    E --> W[("warehouse schema<br/>star schema, 31 MB")]
    D["Plotly dashboard<br/>dashboard.py"]
  end
  W -- "pg_dump -n warehouse<br/>piped to psql (TLS)" --> N
  subgraph Cloud["Neon, AWS US West 2 (Oregon)"]
    N[("Postgres 18.7<br/>warehouse schema, 39 MB<br/>0.25 to 2 CU")]
    H[("Neon point-in-time history")]
  end
  N -. "pgAdmin backup, custom format" .-> B[["neondb_backup.backup<br/>off Neon, on a laptop"]]
  N --- H
  N -- "reads via DATABASE_URL" --> D
```


### 4.3 Check query baseline

`Cloud_Deployment/check_query.sql` returns each table's row count, one total and one known record.

| Item | Baseline |
|---|---|
| Row counts | dim_date 365, dim_site 700, dim_segment 2, dim_rate_plan 5, fact_site_day 255,500 |
| Total | gross margin $156,261.00 |
| Known record | site 1 on 2025-06-15: 0.033234 MWh, revenue $1.93, gross margin $0.27 |

### 4.4 RTO/RPO log

| Item | Value |
|---|---|
| Backup taken (time, tool) | 8:11 PM MST, Dec 9, pgAdmin Backup, custom format |
| What was broken (time) | 8:12 PM: `DROP TABLE warehouse.fact_site_day CASCADE;` in the Neon SQL Editor |
| Restore finished (time) | 8:13 PM: pgAdmin Restore with Clean before restore. pgAdmin reported "process failed" because of harmless "already exists" errors on existing objects; the check query then matched the baseline. |
| Achieved RPO | 1 minute (backup 8:11 PM to failure 8:12 PM) |
| Rows lost | 0 (no writes between the backup and the failure) |
| Achieved RTO | 2 minutes (failure 8:12 PM to verified with the check query 8:14 PM) |
| Check query matches baseline? | Yes: identical row counts, total and known record |

## 5. Deployment choice, alternatives and service levels

**Chosen: Neon (free plan).** It is managed PostgreSQL, so our SQL and `pg_dump` files work
unchanged. It is free for a 31 MB warehouse, it scales to zero when idle, and its console reports
the size and compute figures the brief asks for.

**Rejected alternatives** (decision D21):

- **PostgreSQL on an Azure VM.** It gives full control, but we would patch the OS, configure backups
  and pay for the VM while it is idle. That is too much administration for a three-person team with
  days to deliver.
- **Supabase.** It is also managed PostgreSQL with a free plan, but it bundles authentication, storage
  and an API we do not need, and free projects pause after a week of inactivity.

**What we would promise.** **RPO: 24 hours** from a nightly pgAdmin/`pg_dump` backup kept off Neon,
which Neon's own point-in-time history can tighten (its window is shown on the console's Backup & Restore page; we did not rely on it). A lower RPO is not needed, because the warehouse is rebuilt from the
operational database by the ETL in about 15 seconds. **RTO: 1 hour**, against an achieved 2 minutes in the drill, which leaves a wide margin for finding the failure and for a larger database.

## 6. Security and administration

- **Access control.** Neon credentials are only ever in `.env` (gitignored) as `NEON_URL`. The
  dashboard reads its connection string from the environment. Known gap: we did not create a read-only role on Neon, so a dashboard pointed at Neon would connect as the owner role. A read-only role is the first thing we would add. The Neon password was also typed into a Claude Code session to run the load, so it was reset afterwards.
- **Encryption.** Neon requires TLS for connections (`sslmode=require`) and encrypts data at rest.
- **Data minimisation.** Only the warehouse goes to the cloud. Customer names are the only personal
  data in it (on `dim_site`), and they are synthetic.
- **Backups.** A pgAdmin backup file, tested by the restore drill in section 4. Neon keeps its own
  history for point-in-time restore.

## 7. On-premises versus cloud management

| | On-premises | Cloud (Neon) |
|---|---|---|
| **Cost** | Up-front hardware and licences, plus power, space and staff time. Paid whether the server is busy or idle. | Nothing up front; pay for storage and compute used. Our warehouse fits the free plan, and scale-to-zero means idle time costs nothing. The cost grows with use, and egress and premium features cost extra. |
| **Flexibility** | Full control over version, extensions, configuration and where the data lives. Every upgrade, patch and backup is our job. | A new database or branch in seconds, and backups and patching are handled for us. We accept the provider's versions, extensions and regions, and a cold start after scale-to-zero. |
| **Scalability** | Limited by the hardware we bought; scaling means buying and installing more, which takes weeks. | Compute scales up and down automatically and storage grows on demand. The limits are the plan's caps (0.5 GB on the free plan) and the budget. |

For a small analytics warehouse that is queried in bursts, the cloud wins on cost and
administration. On-premises makes more sense for large, steady workloads or data that must stay on
site, such as our full hourly interval data (decision D13).

## 8. Individual contributions

| Member | Role | Specific tasks |
|---|---|---|
| Noah Jobse | Cloud and planning lead | Phase 4 plan and team briefs (D21); Neon project and deployment (loading the warehouse with `load_to_neon.sh`); check query and baseline; architecture diagram; pgAdmin backup, break and restore drill with the RTO/RPO log; report sections 4 to 6 |
| Melody Shih | ETL and report lead | ETL SQL (`02_etl.sql`) and transformation log; ran the ETL twice and recorded row counts; ran the acceptance checks; technical report |
| Altesse Imena | Warehouse and dashboard lead | Star schema DDL, grain, diagram and acceptance checks (D22); Plotly dashboard with KPIs, four visuals and recommendations **[Altesse: confirm or edit]** |

## 9. AI-use note

- **Melody:** drafted the ETL SQL and the technical report from the team's decisions and results. Claude Code was used in setting up the local PostgreSQL for testing the ETL.
- **Noah:** Claude Code wrote `Cloud_Deployment/check_query.sql` and `load_to_neon.sh`, ran the load to Neon, drafted the architecture diagram and filled sections 4 to 6 from the results. Noah created the Neon project, took the pgAdmin backup, broke the table and ran the restore, and supplied the times and figures.
- **Altesse:** **[Altesse]**

## Appendices

- A. `Warehouse_Schema/01_warehouse.sql` (schema script)
- B. `ETL/02_etl.sql` and `ETL/transformation_log.md`
- C. `Cloud_Deployment/check_query.sql` output (baseline and after restore)
- D. `Warehouse_Schema/warehouse_checks.sql` output
