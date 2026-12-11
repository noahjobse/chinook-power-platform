# Chinook Power, Phase 2 Implementation Report

DBAD 4000, Group 5: Noah Jobse, Melody Shih, Altesse Imena.

## 1. Environment setup

_Owner: Noah._

**PostgreSQL** runs locally in Docker Compose (`postgres:16` image). `SELECT version()` reports
**PostgreSQL 16.14** on Debian, x86_64. Two commands bring the whole platform up: `make db-migrate`
starts the container and applies every migration, and `make load SITES=700 YEARS=1` generates and
bulk-loads the synthetic data (the graded seed, decision D16: 700 sites × 1 year, ~6.13M meter
readings). Local credentials are the non-secret defaults `chinook:chinook`.

**Client tools:** `psql` inside the container (`make psql`, or `docker compose exec postgres psql`)
for running and verifying the queries; the Grafana dashboards (Altesse) read the same database over a
separate read-only login.

**Migration tooling:** `dbmate` (image `amacneil/dbmate:2`) runs pure-SQL up/down migrations and
re-dumps the consolidated `db/schema.sql`, so the schema stays version-controlled and reproducible for
the whole team. The Firebase / Firestore side of the environment is below.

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

_Owner: Noah (SQL + JSONB), Melody (NoSQL)._

**Relational schema (PostgreSQL).** Master data is normalised to 3NF. Two supertype/subtype
hierarchies use class-table inheritance: `rate_plan` → `fixed_rate_plan` / `floating_rate_plan`, and
`customer` → `residential_customer` / `commercial_customer`, each with disjointness enforced by a
composite `(id, type)` foreign key, so there are no nullable "pricing or business" columns. A
`contract` links to its sites through a many-to-many associative table `contract_site`; a GiST
`EXCLUDE` constraint (`contract_site_no_overlap`) guarantees at most one active contract covers a site
at any time, which query #9's stored procedure relies on for its rollback path. `NUMERIC` is used for
every money and volume column (never float). The fact table `meter_reading` is **range-partitioned by
month** (`reading_ts`), which keeps the ~6.13M-row analytical scans (queries #1, #2, #4, #10) pruned
to the months they touch.

**Which data lives where.** PostgreSQL is authoritative for everything relational and money-bearing:
customers, sites, contracts, rate plans, and the interval meter readings. **Firestore** holds the raw
AESO pool-price payloads (semi-structured, changing shape, written and read whole) as a landing zone,
see the NoSQL section below. The **JSONB projection** of `contract` (`contract_document`) is a third,
derived store: a read-optimised document rebuilt from the relational tables, not a separate source of
truth.

**Steps and challenges (SQL + JSONB).** Each query was written against the real schema and run on the
700-site seed (outputs in Section 6). Two date-sensitive queries (#3 "no readings in 30 days") use a
data-relative reference (`max(reading_ts) - 30 days`) rather than `now()`, because the seed's readings
end 2025-12-31; anchoring to "today" would wrongly flag every contract. The JSONB populate strips null
pricing keys so a FIXED document carries only `price_per_mwh` and a FLOATING one only its
adder/floor/cap.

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

_Owner: Noah._ The 10 queries live in `../Query_Portfolio/`, each as a `.sql` file with a header
comment stating its business question. All were run against the 700-site seed; representative outputs
are in Section 6.

| # | Business question | Technique | Result on the seed |
|---|---|---|---|
| 1 | Energy used per month per customer segment | `date_trunc` + `SUM` + `GROUP BY` | 12 months × {RES, SML_COMM}, clear seasonal trend |
| 2 | The 10 highest-consuming sites in 2025 | ranking: `ORDER BY ... DESC LIMIT 10` (+ `site_id` tiebreaker) | top site ≈ 151.8 MWh |
| 3 | Active contracts with no meter reading in the last 30 days | anti-join: `NOT EXISTS`, data-relative cutoff | 0 (the active book is fully metered through December) |
| 4 | Customers above the 90th percentile of total consumption | `percentile_cont(0.9) WITHIN GROUP` | 38 customers above the 181.62 MWh threshold |
| 5 | Gross margin per site per month | multi-CTE + join to a $50/MWh reference price | see `05_*.sql` / dashboards |
| 6 | Fixed vs floating price exposure of the active book | conditional aggregation (`FILTER`) | 410 fixed / 290 floating sites; 46.7% of volume floating |
| 7 | Each site's current active contract and plan (reusable view) | `CREATE VIEW` over the M:N + subtype tables | one row per currently-covered site |
| 8 | Keep an audit history of contract status changes | `AFTER UPDATE` trigger + audit table | demo logged ACTIVE→CANCELLED |
| 9 | Sign a contract and its site links atomically | stored procedure + transaction | commit inserts both rows; a taken site hits the `EXCLUDE` and rolls the whole call back |
| 10 | 7-day rolling average of daily consumption per segment | window frame `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` | smooth rolling series per segment |

Queries #5 and #7 were written earlier (see Section 8); #1–#4, #6, #8–#10 were implemented for this
phase.

Dashboards and business insights built on queries #5 and #7 (Altesse): see
[`DASHBOARDS.md`](DASHBOARDS.md), with screenshots in `screenshots/dashboard_*.png`.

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

_Owner: Noah._ Files in `../OO_JSONB_Mapping/`.

**The class.** `contract_class.md` models `contract` as an object with a Mermaid class diagram:
`RatePlan` is a base class with `FixedRatePlan` / `FloatingRatePlan` subclasses (inheritance, mirroring
the schema's supertype/subtype), and a `Contract` is composed of one `RatePlan` plus a list of covered
`Site` objects (composition).

**The JSONB table and populate.** `contract_document(contract_id, doc jsonb, built_at)` (dbmate
migration, GIN index on `doc`) holds one document per contract. `populate_contract_document.sql` builds
each `doc` from the relational tables with `jsonb_build_object`: the rate plan as a nested object
(`jsonb_strip_nulls` drops the pricing fields that don't apply to that plan type) and the covered sites
as a `jsonb_agg` array. It is re-runnable via `ON CONFLICT (contract_id) DO UPDATE`. Running it built
**603 documents**. Example:

```json
{ "status": "ACTIVE", "start_date": "2025-01-01", "end_date": null,
  "contract_number": "C0000001",
  "rate_plan": { "type": "FLOATING", "plan_name": "Float +8", "rate_plan_id": 4, "adder_per_mwh": 8.00 },
  "sites": [ { "city": "Calgary", "site_id": 1, "segment_code": "RES" } ] }
```

**Reading inside the JSON.** `read_inside_json.sql` does two reads: (1) nested-object extraction, pull
`cap_per_mwh` out of the embedded rate_plan and count the sites with `jsonb_array_length` for floating
plans that carry a cap; and (2) a containment lookup `doc @> '{"sites":[{"site_id":1}]}'` that is served
by the GIN index, finding the contract covering a given site. Both return correctly (Section 6).

**Advantages:** the whole contract is one self-describing document, read in a single fetch with no
joins, API/JSON-ready, and extensible without a migration. **When to stay relational:** when
referential integrity and business rules must be enforced (the foreign keys and the one-active-
contract-per-site `EXCLUDE`), and for the analytical joins to `meter_reading`. The relational tables
stay authoritative; the document is a derived projection.

## 6. Verification (screenshots / query outputs)

_Owner: all._ Screenshots proving successful execution in PostgreSQL and Firestore, in
`screenshots/`.

### PostgreSQL (Noah)

All ten queries and the JSONB mapping were run with `psql` against the 700-site seed (2025 readings).
Representative outputs:

```
-- #2 top 10 sites (2025): site_id | segment | customer | total_mwh_2025
   322 | SML_COMM | Customer 000341 | 151.785182   ... (10 rows)
-- #4 customers above p90: 38 rows; p90 threshold = 181.62 MWh; top customer 514.47 MWh
-- #6 fixed vs floating exposure:
   fixed_sites | fixed_mwh | floating_sites | floating_mwh | floating_share_pct
   410         | 15433.49  | 290            | 13496.68     | 46.7
-- #3 contracts with no readings in 30 days: 0 rows (the active book is fully metered through December)
-- #8 trigger: UPDATE contract status -> audit row (contract 1, ACTIVE -> CANCELLED) logged
-- #9 procedure:
     commit path  -> contract_rows=1, site_links=1 (both inserted together)
     rollback path-> ERROR: conflicting key value violates exclusion constraint
                     "contract_site_no_overlap"; demo_txn_2_contracts = 0 (no orphan)
-- JSONB: populate built 603 documents; read @> '{"sites":[{"site_id":1}]}' -> contract C0000001
```

Full per-query output and the dashboards are reproducible with `make load` then running each
`Query_Portfolio/*.sql`.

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
| Noah Jobse | Operational DB + queries + JSONB + coordination | Owns the PostgreSQL platform (3NF schema, the two CTI subtype hierarchies, the `contract_site` M:N with the one-active-contract-per-site `EXCLUDE`, the month-partitioned `meter_reading` fact, dbmate migrations, the Docker/`make` workflow); set the design for and delivered the 10-query portfolio (aggregation, ranking, anti-join, percentile + rolling windows, conditional aggregation, the reusable view, the audit trigger, and the atomic sign-contract procedure), each verified on the 700-site seed; built the `contract` OO/JSONB mapping (class diagram, `contract_document` populate = 603 docs, GIN-indexed reads); assembled this report and coordinated the three layers. See the AI-use note (Section 8). |
| Melody Shih | Firestore datastore lead | Provisioned the Firebase project `chinook-power-g5` and its Firestore database from the terminal with `gcloud`; chose Google sign-in credentials over a service-account key (D17) and updated both Phase 2 READMEs to match; wrote the AESO price-event seed (60 documents with a forecast array, nested `meta` map, and a schema-version-2 `demand` map), the CRUD demonstration, and the two Firestore queries (filter + ordering, aggregate count); seeded the real collection, ran and verified the scripts, and recorded the output; directed and reviewed the Firestore report sections (design, complementarity, authoritative copy, verification); opened PR #36. |
| Altesse Imena | Dashboards + insights | Built the historical-margin and exposure Grafana dashboards on queries #5 and #7, provisioned as code (data source, dashboards, read-only database login); added the materialized views and `dash_margin_*` functions that reproduce query #5 at any wholesale price in ~10 ms, with tests and CI; wrote the business-insight write-up (`DASHBOARDS.md`) and its recommendations, checked against AESO's published 2024 and 2025 pool prices. |

## 8. AI-use note

_Owner: all._ Disclosure of AI assistance on this phase, for honesty.

- Noah (operational DB, SQL queries, JSONB): I used Claude Code (Anthropic) as a coding assistant for
  the eight queries built this phase (#1-4, 6, 8-10) and the JSONB mapping. I made the design decisions
  myself: for each query the technique and the specific choices (tie handling, the data-relative
  reference dates, the percentile method, the exposure metric, the window frame), and for the JSONB the
  document shape and the two reads. Claude wrote the SQL to those decisions and ran it against the
  700-site seed; I reviewed every query and its output and I am responsible for the content. Queries #5
  and #7 were written earlier, also with Claude, while I was ill. The schema, migrations, and data
  pipeline follow the team's working agreement: humans design, Claude scaffolds and tests.
- Altesse (dashboards + insights): Claude Code wrote the dashboard work at my request: the Grafana
  dashboards and provisioning, the dashboard SQL objects, their tests, and the first draft of
  `DASHBOARDS.md`. I set the scope and am responsible for the content.
