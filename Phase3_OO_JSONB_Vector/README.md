# Phase 3 — Object-Oriented, JSONB and Vector Databases

DBAD 4000 · Chinook Power · Group 5 (Noah Jobse, Altesse Imena, Melody Shih).

Phase 3 extends the Phase 2 Chinook Power database with a **customer support ticket** system that
exercises all three structures in one place:

- **Object-oriented hierarchy (Part A):** `ticket` → `BILLING` / `OUTAGE` / `METER`, mapped with
  **single-table inheritance** (one table + a type discriminator + CHECK-enforced subtype columns).
- **JSONB (Part B):** `ticket.details` holds per-ticket varying attributes with a nested
  `interactions` array, a validating CHECK, and a GIN index.
- **Vector search (Part C):** `ticket.body` is embedded with **all-MiniLM-L6-v2 (384-dim)** and
  searched by meaning via an **HNSW** cosine index.
- **Part D** combines vector similarity + a hierarchy condition + a JSONB condition in one query.

## Folders

| Folder | Contents |
|---|---|
| `Design_Plan/` | The 1-2 page design plan (hierarchy + mapping choice, JSONB vs relational, embedding model, authoritative data). |
| `Diagrams/` | UML class diagram (Part A) + data-pipeline diagram. |
| `SQL_Scripts/` | `01` schema/hierarchy, `02` load tickets, `03` load embeddings, `04` JSONB (Part B), `05` vector (Part C), `06` combined (Part D). |
| `Embeddings/` | `generate_tickets.py`, `make_embeddings.py`, `requirements.txt`. |
| `Query_Results/` | Query outputs / screenshots, and the precision@5 evaluation table. |
| `Technical_Report/` | The 3-5 page technical report. |

## Setup and run order

Local Docker Postgres with pgvector (same pattern as CA3):

```bash
docker run -d --name chinook-pg -e POSTGRES_PASSWORD=chinook -e POSTGRES_USER=chinook \
  -e POSTGRES_DB=chinook -p 5432:5432 pgvector/pgvector:pg17
export DATABASE_URL=postgresql://chinook:chinook@localhost:5432/chinook

# 1. Phase 2 base data must exist first (customers, sites, meters):
python db/synthetic/generate.py --sites 700 ...        # see Phase 2 README

# 2. Phase 3:
psql "$DATABASE_URL" -f Phase3_OO_JSONB_Vector/SQL_Scripts/01_ticket_hierarchy.sql
python Phase3_OO_JSONB_Vector/Embeddings/generate_tickets.py --count 2500 --out tickets.csv
psql "$DATABASE_URL" -f Phase3_OO_JSONB_Vector/SQL_Scripts/02_load_tickets.sql
pip install -r Phase3_OO_JSONB_Vector/Embeddings/requirements.txt
python Phase3_OO_JSONB_Vector/Embeddings/make_embeddings.py --in tickets.csv
psql "$DATABASE_URL" -f Phase3_OO_JSONB_Vector/SQL_Scripts/03_load_embeddings.sql
# then 04 / 05 / 06 for the Part B / C / D queries.
```

Enable pgvector: the `pgvector/pgvector` image has it; `01_ticket_hierarchy.sql` runs
`CREATE EXTENSION IF NOT EXISTS vector;`.

## Embeddings

- Model: **all-MiniLM-L6-v2**, version per `sentence-transformers` in `requirements.txt`, **384**
  dimensions, embeddings L2-normalized (cosine `<=>`).
- Regenerate: `python make_embeddings.py --in tickets.csv` rewrites `03_load_embeddings.sql`.

## Text dataset — source, licence, size

- **AI-generated** synthetic support tickets (≥2,000 rows) produced by `generate_tickets.py` from
  themed phrase banks, linked to the Phase 2 customers/sites/meters. Licence: team-owned (our own
  generated text). Generation method + tool disclosed here and in the report.

## Credentials

No passwords, keys or connection strings are committed. Supply the DB connection via the
`DATABASE_URL` environment variable (example above). `.env` / local config stays gitignored.

## Dependencies / environment

- PostgreSQL + pgvector (Docker `pgvector/pgvector:pg17`), `psql` / pgAdmin 4 or VS Code.
- Python 3.12, `sentence-transformers`, `psycopg` (see `Embeddings/requirements.txt`).
