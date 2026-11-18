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
| `Diagrams/` | UML class diagram (Part A) + data-pipeline diagram: Mermaid source (`.mmd`) with rendered `.png` / `.svg`. |
| `SQL_Scripts/` | `01` schema/hierarchy, `02` load tickets, `03` load embeddings, `04` JSONB (Part B), `05` vector (Part C), `06` combined (Part D). |
| `Embeddings/` | `generate_tickets.py`, `make_embeddings.py`, `requirements.txt`, and `rerun_part_c.sh` (regenerate + re-embed + rerun the Part C evaluation). |
| `Query_Results/` | Query outputs / screenshots; `part_c_evaluation.md` has the precision@5 table and the Part C findings. |
| `Technical_Report/` | The 3-5 page technical report. |

## Setup and run order

Local Docker Postgres with pgvector (same pattern as CA3):

```bash
docker run -d --name chinook-pg -e POSTGRES_PASSWORD=chinook -e POSTGRES_USER=chinook \
  -e POSTGRES_DB=chinook -p 5432:5432 pgvector/pgvector:0.8.7-pg18   # PostgreSQL 18 + pgvector 0.8.7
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
# then 04 / 05 / 06 for the Part B / C / D queries, e.g. Part C:
psql "$DATABASE_URL" -f Phase3_OO_JSONB_Vector/SQL_Scripts/05_vector_queries.sql \
  > Phase3_OO_JSONB_Vector/Query_Results/05_vector_queries_output.txt
```

(If port 5432 is taken by another local PostgreSQL, map a different host port, e.g. `-p 5434:5432`,
and use it in `DATABASE_URL`.) `02` and `03` read `tickets.csv` / `embeddings.csv` from the current
directory, so run them from the folder where those files were written.

**One-step rerun (bonus):** `Embeddings/rerun_part_c.sh --regenerate` rebuilds the ticket table,
regenerates the tickets, re-embeds them, loads the vectors and reruns the Part C evaluation into
`Query_Results/` (needs `DATABASE_URL`; omit `--regenerate` to re-embed the existing `tickets.csv`).

Enable pgvector: the `pgvector/pgvector` image has it; `01_ticket_hierarchy.sql` runs
`CREATE EXTENSION IF NOT EXISTS vector;`.

## Embeddings

- Model: **all-MiniLM-L6-v2**, version per `sentence-transformers` in `requirements.txt`, **384**
  dimensions, embeddings L2-normalized (cosine `<=>`).
- Regenerate: `python make_embeddings.py --in tickets.csv` writes `embeddings.csv` and rewrites
  `03_load_embeddings.sql` (both git-ignored, regenerated from the tickets). It also reports how many
  bodies exceed the model's 256-token input limit (none do: the longest is 58 tokens).
- Query phrases for Part C/D are embedded with the same model into the `search_phrase` table. The five
  Part C searches are worded as a support agent would type them, not copied from the generator's
  phrase banks, so precision@5 tests meaning rather than shared words.

## Text dataset — source, licence, size

- **AI-generated** synthetic support tickets (≥2,000 rows) produced by `generate_tickets.py` from
  themed phrase banks, linked to the Phase 2 customers/sites/meters. Licence: team-owned (our own
  generated text). Generation method + tool disclosed here and in the report.
- **Size and quality (2,500 tickets, seed 42):** 0 empty bodies; 57–229 characters (mean 126); 0
  rows over the model's input limit; 2,012 distinct bodies (488 rows repeat a common complaint word
  for word, at most 9 copies, kept as realistic). Each body is composed from an optional opener, one
  of several phrasings of the issue, an optional detail and an optional closing line. Full review:
  `Query_Results/part_c_evaluation.md`.

## Credentials

No passwords, keys or connection strings are committed. Supply the DB connection via the
`DATABASE_URL` environment variable (example above). `.env` / local config stays gitignored.

## Dependencies / environment

- PostgreSQL + pgvector (Docker `pgvector/pgvector:pg17`), `psql` / pgAdmin 4 or VS Code.
- Python 3.12, `sentence-transformers`, `psycopg` (see `Embeddings/requirements.txt`).

## Parts A, B and D: scripts and outputs

- `SQL_Scripts/01a_hierarchy_demo.sql`: Part A demonstrations (inheritance, polymorphic priority,
  the subtype CHECKs and the resolve trigger). Read-only; its changes are rolled back.
- `SQL_Scripts/04_jsonb_queries.sql`: Part B. Adds the `ticket_details_valid` CHECK, then runs the
  containment, JSON path, array-to-rows join, `jsonb_set` (rolled back) and EXPLAIN statements.
  Run it after `02`. It is safe to rerun.
- Outputs are in `Query_Results/`: `01a_hierarchy_demo_output.txt`, `04_jsonb_queries_output.txt`,
  `06_combined_query_output.txt`, and the Part B findings in `part_b_jsonb_notes.md`. Each output
  file's header says what it was run on.
- Re-render the diagrams after editing the `.mmd` files:
  `npx -p @mermaid-js/mermaid-cli@11.4.2 mmdc -i Diagrams/<name>.mmd -o Diagrams/<name>.png -b white -s 2`

## AI assistance

The team made every design decision in this phase (the ticket slice, the single-table mapping and
why the other two were rejected, the JSONB shape, the embedding model/distance/index, the Part D
request). AI (Claude, via Claude Code) was used to write the ticket generator and the embeddings
script, and to implement the SQL to those decisions (the `ticket` schema with its CHECK
constraints, the polymorphic `ticket_priority` function + `ticket_triage` view, the `resolve_ticket`
operation, the resolved-status trigger, and the Part D query). All of it was reviewed and run by the
team against a local pgvector database. The ticket text is synthetic (generated by
`generate_tickets.py`); only invented data is used.

Part B, the diagrams and the technical report (Melody): Claude (Claude Code) wrote the Part B SQL
(`04_jsonb_queries.sql`), the Part A demonstration script (`01a_hierarchy_demo.sql`), the Part B
notes, both diagrams (as Mermaid source) and the first draft of the technical report, to the team's
Phase 3 brief. It also ran Parts A, B and D on a local PostgreSQL 18 to record the outputs. Melody
reviewed the queries, the results and the report.
