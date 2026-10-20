# Chinook Power, Phase 2 Implementation Report

DBAD 4000, Group 5: Noah Jobse, Melody Shih, Altesse Imena.

> Skeleton. Each section lists what it must cover (from the rubric) and who writes it. Replace the
> prompts with the real content; drop screenshots in `screenshots/` and reference them.

## 1. Environment setup

_Owner: Noah._ Cover:

- PostgreSQL version (run `SELECT version();`), and that it runs locally in Docker Compose.
- Client tools used (psql in the container; pgAdmin / DBeaver if used for screenshots).
- The Firebase project setup (project id, `firebase-admin` SDK). _Input from Melody._
- Migration tooling (dbmate) and how to bring the DB up (`make db-migrate`, `make load`).

## 2. Design choices: SQL, NoSQL, and JSONB

_Owner: Noah (SQL + JSONB), Melody (NoSQL)._ Cover:

- Key schema choices (3NF master data; the fixed/floating rate-plan supertype-subtype; the
  `contract` <-> `site` M:N with the one-active-contract-per-site EXCLUDE; the partitioned
  `meter_reading` fact). Constraints and indexes and why.
- Which data lives in which store and why: Postgres (authoritative numeric + relational),
  Firestore (raw semi-structured AESO payloads), and the JSONB projection of `contract`.
- Key implementation steps and challenges.

## 3. SQL query portfolio

_Owner: Noah._ The 10 queries live in `../Query_Portfolio/`. For each: one line on the business
question, the technique it demonstrates, and a screenshot or excerpt of its output.

Dashboards and business insights built on queries #5 and #7 (Altesse): see
[`DASHBOARDS.md`](DASHBOARDS.md), with screenshots in `screenshots/dashboard_*.png`.

## 4. Firestore datastore

_Owner: Melody._ Cover: the collection + document shape (nested map/array/subcollection), the CRUD
demonstration, the two queries, and the complementarity + authoritative-copy paragraph.

## 5. Object-oriented / JSONB mapping

_Owner: Noah._ The `contract` class (`../OO_JSONB_Mapping/contract_class.md`), the JSONB table and
populate script, and the read-inside-JSON query with its output. Advantages of the approach and
when you would keep the entity fully relational.

## 6. Verification (screenshots / query outputs)

_Owner: all._ Screenshots proving successful execution in PostgreSQL and Firestore, in
`screenshots/`.

## 7. Individual contributions

_Owner: all (Noah assembles)._ List every team member with specific, task-based contributions.

| Member | Role | Specific contributions this phase |
|---|---|---|
| Noah Jobse | Operational DB + queries + JSONB + coordination | _e.g. schema + migrations, the 10-query portfolio, the contract JSONB mapping, report assembly_ |
| Melody Shih | Firestore datastore | _e.g. Firebase setup, the AESO payload seed, CRUD + the two Firestore queries_ |
| Altesse Imena | Dashboards + insights | Built the historical-margin and exposure Grafana dashboards on queries #5 and #7, provisioned as code (data source, dashboards, read-only database login); added the materialized views and `dash_margin_*` functions that reproduce query #5 at any wholesale price in ~10 ms, with tests and CI; wrote the business-insight write-up (`DASHBOARDS.md`) and its recommendations, checked against AESO's published 2024 and 2025 pool prices. |

## 8. AI-use note

_Owner: all._ Per the repo working agreement: humans hand-wrote the consequential SQL and logic;
Claude Code scaffolded repo structure, wrote the tests, and reviewed. Note it here for honesty.

- Altesse (dashboards + insights): Claude Code wrote the dashboard work at my request: the Grafana
  dashboards and provisioning, the dashboard SQL objects, their tests, and the first draft of
  `DASHBOARDS.md`. I set the scope and am responsible for the content.
