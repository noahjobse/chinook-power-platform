# Firestore NoSQL prototype (Melody)

The document-shaped part of the domain: **raw AESO price-event payloads**. Each AESO poll returns
a semi-structured JSON payload (pool price, a forecast array, nested metadata) whose shape varies
over time. That is a natural fit for a document store and does not just copy a relational table.

**Complementarity / authoritative copy:** PostgreSQL holds the cleaned, authoritative numeric
price series that feeds the analytics. Firestore is the raw landing zone / event log for the
payloads as they arrive. Where a value appears in both, Postgres is authoritative.

## What to build (rubric)

- A collection of **at least 50 documents** using at least one **nested map, array, or
  subcollection** (the forecast array + a nested metadata map already satisfy this; a per-event
  `revisions` subcollection is an easy third).
- **CRUD**: create, read, update, delete, demonstrated.
- **At least two queries** via the Firestore SDK or console (e.g. a filter combined with ordering,
  and an aggregate count).
- A short write-up of how this complements the relational system and which store is authoritative.

## Suggested layout (you write the code)

```
NoSQL_Prototype/
  seed.py       # generate + write 50+ price-event documents (firebase-admin)
  crud.py       # one create / read / update / delete demonstration each
  queries.py    # query 1: filter + order; query 2: aggregate count
  requirements.txt   # firebase-admin
  notes.md      # complementarity + authoritative-copy paragraph + screenshots
```

## Runtime + credentials

- Real Firebase project, driven by the `firebase-admin` Python SDK (more screen-reader-friendly
  than the console; use the console only for screenshots).
- **Do not commit the service-account key.** Download it from the Firebase console, keep it out of
  the repo, and point the SDK at it:

  ```bash
  pip install firebase-admin
  export GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/serviceAccountKey.json
  python seed.py
  ```

  The repo gitignores `**/serviceAccountKey.json` and `**/*-firebase-adminsdk-*.json`. Record the
  Firebase **project id** (not the key) in `notes.md` so the report can cite the setup.

## Document shape (example)

```json
{
  "market": "AESO",
  "pool_price_cad_mwh": 48.72,
  "ts": "2026-10-13T18:00:00Z",
  "forecast": [49.1, 51.3, 55.0, 60.2],
  "meta": { "source": "AESO CSD", "interval_min": 60, "provisional": true }
}
```
