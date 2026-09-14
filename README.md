# Chinook Power Data Platform

DBAD 4000 (Advanced Database) semester project, Group 5. A data platform for a hypothetical
Alberta electricity retailer (**Chinook Power Ltd.**) that attributes gross margin to the hour,
site and contract, and surfaces live wholesale-price exposure. Built on real AESO market data plus
synthetic customer load. Storage spans **PostgreSQL** (operational + live) and a **BigQuery**
warehouse (dbt); the two enable a row-store vs columnar-cloud performance study.

See [`docs/`](docs/) for the proposal architecture, the [ERD](docs/erd.md), and the
[normalization rationale](docs/normalization-rationale.md).

## Layers

| Dir | Layer | Status | Owner |
|---|---|---|---|
| [`db/`](db/) | Operational PostgreSQL (3NF master data + partitioned interval fact) | **Built** | Noah |
| [`ingestion/`](ingestion/) | AESO batch + scheduled micro-batch (PySpark) ingestion | Stub | Melody |
| [`transform/`](transform/) | dbt star schema + Type-2 SCDs (warehouse) | Stub | Altesse |
| [`orchestration/`](orchestration/) | Dagster assets / scheduling | Stub | Melody |
| [`grafana/`](grafana/) | Dashboards (live exposure + historical margin) | Stub | team |
| [`api/`](api/) | FastAPI over the DB, for the frontend's accessible pieces | Stub | team |
| [`frontend/`](frontend/) | Designed, accessible app embedding Grafana (DSGN 4000) | Stub | team |
| [`infra/`](infra/) | Azure VM + Docker deployment | Stub | Noah |

## Quick start (operational DB)

Prerequisites: Docker + Docker Compose, Python 3.12.

```bash
cp .env.example .env
make db-migrate        # start Postgres + apply migrations (writes db/schema.sql)
make venv              # one-time: create the Python venv for tests + generator
make test              # run the schema / constraint / generator tests
make load              # generate + load synthetic data (default 500 sites x 1 year)
make psql              # poke around
```

Full-scale load (5,000 sites x 5 years, ~220M rows) is intended for the cloud VM, not a laptop:
`make load SITES=5000 YEARS=5`.

## Repo conventions

- **Money and volumes are `NUMERIC`, never floating point.**
- Schema changes go through **dbmate migrations** (`make db-new name=...`); never edit
  `db/schema.sql` by hand (it is regenerated).
- One layer per top-level dir; keep cross-layer coupling behind the database contract.
