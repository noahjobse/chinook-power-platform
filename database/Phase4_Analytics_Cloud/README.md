# Phase 4: Analytics and Cloud Administration

Due **Mon Dec 7, 11:59 PM** (/100). Submit on Brightspace: technical report (Word/PDF) + repo link.
Plan and split: [`TEAM-BRIEFS.md`](TEAM-BRIEFS.md). Decisions: D21 in `docs/decisions.md`.

## Setup (rebuild the warehouse and load it into the cloud)

    make venv db-migrate
    make load SITES=700 YEARS=1
    # then, once written: Warehouse_Schema/01_warehouse.sql, ETL/02_etl.sql
    # then: Cloud_Deployment/deploy.md

## Tools and versions
PostgreSQL (version: record from `SELECT version()`), plain SQL ETL, Python Plotly, Neon.

## Credentials
Never commit passwords or connection strings. Put the Neon connection string in `.env`
(gitignored) as `NEON_URL`.

## Dashboards
Plotly dashboard, visuals, what each shows, and recommendations: [`Analytics_Dashboard/README.md`](Analytics_Dashboard/README.md) (screenshots in `Analytics_Dashboard/screenshots/`).
