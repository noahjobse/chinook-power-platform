# Phase 2 team brief, Chinook Power

Group 5 (Noah Jobse, Melody Shih, Altesse Imena). DBAD 4000 Phase 2: Implementation and
Query Mastery. **Due Oct 23, 2026 11:59 PM.**

This is the working plan for the phase: who owns what, in what order, and the decisions we
locked before starting. Phase 1 gave us the model; Phase 2 makes it real and proves we can
query it.

## What we are delivering (from the rubric)

1. PostgreSQL implementation (schema + keys + constraints + indexes) populated with sample data.
2. A portfolio of 10+ SQL queries (joins/nested, aggregation/grouping, views/triggers/procs/
   transactions, business insights).
3. A Firestore NoSQL datastore (50+ documents, nested map/array/subcollection, CRUD, 2 queries).
4. One entity shown as an object-oriented class and mapped to PostgreSQL JSONB, with a query
   that reads inside the JSON.
5. An implementation report (environment, design choices, screenshots, contribution table).
6. A narrated demo video (4-6 minutes).
7. This repository, in the prescribed `Phase2_Implementation/` structure.

## Ownership

| Deliverable | Owner |
|---|---|
| Postgres schema + seed (already built in `db/`) | Noah |
| Query portfolio (the 10 queries) | Noah |
| OO / JSONB mapping (`contract`) | Noah |
| Implementation report assembly | Noah |
| Firestore datastore (AESO payloads) | Melody |
| Dashboards + business-insight write-up | Altesse |
| Demo video (each narrates their slice) | all three |

## Locked decisions

1. **Split**, not one person. Ownership as above.
2. **Repo structure:** a `Phase2_Implementation/` folder inside the existing `chinook-power`
   repo (not a new repo), matching the rubric layout exactly.
3. **Data scale:** keep the realistic big seed (700 sites x 1 year). Dimension tables exceed the
   100-300 band on purpose; the interval fact (`meter_reading`, ~6.1M rows) is large because the
   analytical queries run against it. Every major entity clears the 100-row floor.
4. **Firestore domain:** raw AESO price-event payloads (document-shaped event log), on a real
   Firebase project driven by the `firebase-admin` Python SDK. Postgres holds the authoritative
   numeric series; Firestore is the raw landing zone.
5. **OO/JSONB entity:** `contract` (embeds its rate-plan object + an array of covered sites).
6. **Learning split:** humans hand-write the consequential SQL and logic (per the repo's
   `CLAUDE.md`); Claude Code scaffolds structure, writes tests, and reviews.

## Sequence

**Foundation (done by Noah + CC first, unblocks everyone):** this folder structure, the query
stubs, the JSONB table scaffold, the exported schema DDL, and a verified reproducible seed load.

Then three parallel tracks:

| Track | Owner | First | Then | Last |
|---|---|---|---|---|
| Postgres | Noah | queries 1-6 | queries 7 view, 8 trigger, 9 proc+txn, 10 window | JSONB: `contract` class + read query |
| Firestore | Melody | Firebase project + payload shape | 50+ docs + CRUD + 2 queries | complementarity write-up |
| Dashboards | Altesse | scaffold vs raw tables | wire in Noah's #5 margin + #7 view | insight write-up + contribution input |

**Convergence:** code-complete and merged to `main` (target Oct 20) → report assembly + screenshots
→ record the demo → submit report + video link + repo link to Brightspace (target Oct 22, buffer
before the 23rd).

Critical path is the Postgres track. Firestore is fully independent. Dashboards trail #5/#7 by a
day or two but can scaffold meanwhile.

## How the pieces connect to the repo

- The schema, migrations, and generator live in `db/` (the source of truth), owned by Noah.
- `Phase2_Implementation/` is the graded submission surface: it exports / points to `db/` rather
  than duplicating logic.
- Do not commit any Firebase service-account key. See `NoSQL_Prototype/README.md` and the root
  `Phase2_Implementation/README.md` credentials section.
