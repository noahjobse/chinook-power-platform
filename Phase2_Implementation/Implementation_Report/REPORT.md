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

### Firebase / Firestore (Melody)

| Item | Value |
|---|---|
| Firebase project id | `chinook-power-g5` (display name "Chinook Power") |
| Database | Cloud Firestore, Standard edition, `(default)` database in native mode, free tier |
| Location | `northamerica-northeast1` (Montréal), the closest region to Calgary |
| Provisioning | From the terminal with the Google Cloud CLI (`gcloud` 590.0.0): project, APIs, and database. Firebase was then added to the project once through the Firebase console. |
| Client | Python 3.13 with the `firebase-admin` 7.7.0 SDK (`google-cloud-firestore` 2.34.1), in a virtual environment in `NoSQL_Prototype/.venv` |
| Credentials | Application Default Credentials from a one-time `gcloud auth login --update-adc` browser sign-in, stored in the user's gcloud config folder outside the repo. No service-account key file exists (decision D17). |

The SDK was used instead of the Firebase console for all reads and writes, because it is scriptable and repeatable.

## 2. Design choices: SQL, NoSQL, and JSONB

_Owner: Noah (SQL + JSONB), Melody (NoSQL)._ Cover:

- Key schema choices (3NF master data; the fixed/floating rate-plan supertype-subtype; the
  `contract` <-> `site` M:N with the one-active-contract-per-site EXCLUDE; the partitioned
  `meter_reading` fact). Constraints and indexes and why.
- Which data lives in which store and why: Postgres (authoritative numeric + relational),
  Firestore (raw semi-structured AESO payloads), and the JSONB projection of `contract`.
- Key implementation steps and challenges.

### NoSQL: why Firestore holds the AESO price payloads (Melody)

The document-shaped part of the domain is the raw AESO pool-price feed. Each hourly poll arrives as a
self-contained payload that is written and read whole, has a repeating part (a forecast list) and a
nested part (a metadata map), and changes shape between feed versions. Firestore keeps each payload
exactly as it arrived, as a raw landing zone and event log, without a relational schema or a migration
for every feed change. PostgreSQL keeps everything relational and money-bearing: customers, sites,
contracts, meter readings, and exact `NUMERIC` prices. This is not a copy of a relational table: no
Postgres table has this shape.

**Implementation steps:**

1. Provisioned the Google Cloud project, Firestore database, and Firebase from the terminal.
2. Chose Google sign-in (Application Default Credentials) over a service-account key, so no secret
   file exists to leak (D17).
3. Wrote a deterministic generator (`seed.py`), so every run produces the same 60 documents and the
   tests can compute expected answers in plain Python.
4. Wrote the CRUD functions and two queries, each with pytest tests that run against throwaway
   collections and delete them afterwards.
5. Seeded the real `price_events` collection and recorded the output (Section 6).

**Challenges:**

- **Account setup could not all be done from the terminal.** Creating the project first failed with
  "Callers must accept Terms of Service", and adding Firebase through its API was refused with a
  permission error. Each needed one browser step: accepting the Google Cloud terms, then adding
  Firebase to the existing project in the Firebase console.
- **Money in a store with no decimal type.** Firestore numbers are floating point, which breaks the
  team rule of `NUMERIC` money. Prices are rounded to cents, and these raw payloads are never used for
  calculations; PostgreSQL holds the authoritative prices.
- **Testing against a live database without touching real data.** Each test writes to its own
  randomly named collection and deletes it afterwards, which was confirmed by listing the collections
  after the test runs.

## 3. SQL query portfolio

_Owner: Noah._ The 10 queries live in `../Query_Portfolio/`. For each: one line on the business
question, the technique it demonstrates, and a screenshot or excerpt of its output.

Dashboards and business insights built on queries #5 and #7 (Altesse): see
[`DASHBOARDS.md`](DASHBOARDS.md), with screenshots in `screenshots/dashboard_*.png`.

## 4. Firestore datastore

_Owner: Melody._ Code and full notes in `../NoSQL_Prototype/` (`seed.py`, `crud.py`, `queries.py`,
`notes.md`).

### Collection and document shape

`price_events` holds **60 documents**, one per hourly AESO pool-price poll starting 2026-10-01 00:00
UTC. Document ids are built from market and hour (for example `AESO-2026100100`), so re-running the
seed overwrites the same 60 documents instead of adding duplicates.

| Field | Type | Notes |
|---|---|---|
| `market` | string | always `"AESO"` |
| `pool_price_cad_mwh` | number | CAD/MWh, rounded to cents, between 0 and the 999.99 cap; cheaper overnight and higher in the day (Alberta time), with about 8% of hours spiking |
| `ts` | timestamp | the hour the price applies to |
| `forecast` | **array** of numbers | the next 4 hourly forecast prices |
| `meta` | **nested map** | `source`, `interval_min`, `provisional`, `schema_version` |
| `demand` | **nested map** | only on schema version 2 documents (event 31 onward): `ail_mw` (Alberta Internal Load) and `reserve_margin_pct` |

Example document (event 31, schema version 2):

```json
{
  "market": "AESO",
  "pool_price_cad_mwh": 41.34,
  "ts": "2026-10-02T06:00:00Z",
  "forecast": [49.14, 45.88, 47.24, 45.1],
  "meta": {"source": "AESO pool price report", "interval_min": 60, "provisional": false, "schema_version": 2},
  "demand": {"ail_mw": 10122.6, "reserve_margin_pct": 22.1}
}
```

The `demand` map appearing partway through is deliberate. Real feeds change shape over time, and the
older documents stay valid without any migration. That flexibility is the main reason this data
belongs in a document store.

### CRUD demonstration

`crud.py` has one function per operation. Running it as a script demonstrates all four on the real
collection and leaves it unchanged:

- **Create:** `collection.add(event)` adds a new event and Firestore generates its id.
- **Read:** `document(id).get()` returns the fields, or nothing if the document does not exist.
- **Update:** `document(id).update({...})` changes only the given fields. The demo updates the price
  and `meta.provisional`; the dotted key changes one field inside the nested map and leaves the
  others, such as `meta.source`, untouched.
- **Delete:** `document(id).delete()`; a read afterwards returns nothing.

### The two queries

```python
# Query 1: filter + ordering. Events at or above a price, highest first.
db.collection("price_events")
  .where(filter=FieldFilter("pool_price_cad_mwh", ">=", threshold))
  .order_by("pool_price_cad_mwh", direction=Query.DESCENDING)

# Query 2: aggregate count. How many prices are still provisional.
db.collection("price_events")
  .where(filter=FieldFilter("meta.provisional", "==", True))
  .count()
```

Query 1 filters and orders on the same field, so Firestore needs no composite index. Query 2 is a
server-side aggregation: Firestore returns only the number, not the matching documents. Query 2 also
filters on a field inside the nested `meta` map.

### How Firestore complements PostgreSQL, and which store is authoritative

PostgreSQL is the system of record: strongly related, fixed-shape business data where joins,
constraints, and exact `NUMERIC` money matter. Firestore is the raw landing zone for the AESO feed:
whole payloads of changing shape, kept as they arrived and queryable by themselves without load on
the operational database.

**PostgreSQL holds the authoritative copy of any data that appears in both stores.** The intended
flow is that the ingestion layer reads these raw, possibly provisional payloads, cleans them, and loads
a settled price series into PostgreSQL as `NUMERIC` for billing and margin calculations. Firestore
prices are floating point and are never used for money calculations. As of this phase the cleaned
price series is not loaded into PostgreSQL yet (query 5 uses a constant $50/MWh reference price), so
no price value currently exists in both stores; when one does, PostgreSQL wins.

## 5. Object-oriented / JSONB mapping

_Owner: Noah._ The `contract` class (`../OO_JSONB_Mapping/contract_class.md`), the JSONB table and
populate script, and the read-inside-JSON query with its output. Advantages of the approach and
when you would keep the entity fully relational.

## 6. Verification (screenshots / query outputs)

_Owner: all._ Screenshots proving successful execution in PostgreSQL and Firestore, in
`screenshots/`.

### Firestore (Melody)

Terminal output from running the scripts against project `chinook-power-g5` on 2026-10-21, from
`Phase2_Implementation/NoSQL_Prototype/`.

Seed (`.venv/Scripts/python seed.py`):

```
wrote 60 documents to price_events
```

CRUD (`.venv/Scripts/python crud.py`). The demo document is created and then deleted, so the
collection stays at 60:

```
CREATE  G9EbRYYBAqcrsw0RndNk
READ    price=78.18  provisional=True
UPDATE  price=52.10  provisional=False  source=crud.py demo (untouched)
DELETE  G9EbRYYBAqcrsw0RndNk -> read now returns None
```

Queries (`.venv/Scripts/python queries.py`):

```
Query 1: events at or above $100.00/MWh, highest first (2 found)
  2026-10-01 08:00 UTC  $883.37
  2026-10-02 23:00 UTC  $831.86
Query 2: provisional events (aggregate count): 25
```

Both results match the generated data computed independently in Python (2 spikes at or above $100;
25 of 60 events provisional). After the runs, a collection listing showed only `price_events`, with
60 documents.

Tests (`.venv/Scripts/python -m pytest`): 20 pytest tests covering document shape, the 50-document
floor, the CRUD round trip, and both queries. All 20 pass.

## 7. Individual contributions

_Owner: all (Noah assembles)._ List every team member with specific, task-based contributions.

| Member | Role | Specific contributions this phase |
|---|---|---|
| Noah Jobse | Operational DB + queries + JSONB + coordination | _e.g. schema + migrations, the 10-query portfolio, the contract JSONB mapping, report assembly_ |
| Melody Shih | Firestore datastore lead | Provisioned the Firebase project `chinook-power-g5` and its Firestore database from the terminal with `gcloud`; chose Google sign-in credentials over a service-account key (D17) and updated both Phase 2 READMEs to match; wrote the AESO price-event seed (60 documents with a forecast array, nested `meta` map, and a schema-version-2 `demand` map), the CRUD demonstration, and the two Firestore queries (filter + ordering, aggregate count); seeded the real collection, ran and verified the scripts, and recorded the output; directed and reviewed the Firestore report sections (design, complementarity, authoritative copy, verification); opened PR #36. |
| Altesse Imena | Dashboards + insights | Built the historical-margin and exposure Grafana dashboards on queries #5 and #7, provisioned as code (data source, dashboards, read-only database login); added the materialized views and `dash_margin_*` functions that reproduce query #5 at any wholesale price in ~10 ms, with tests and CI; wrote the business-insight write-up (`DASHBOARDS.md`) and its recommendations, checked against AESO's published 2024 and 2025 pool prices. |

## 8. AI-use note

_Owner: all._ Per the repo working agreement: humans hand-wrote the consequential SQL and logic;
Claude Code scaffolded repo structure, wrote the tests, and reviewed. Note it here for honesty.

- Altesse (dashboards + insights): Claude Code wrote the dashboard work at my request: the Grafana
  dashboards and provisioning, the dashboard SQL objects, their tests, and the first draft of
  `DASHBOARDS.md`. I set the scope and am responsible for the content.
