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
  requirements.txt   # firebase-admin, pytest
  notes.md      # complementarity + authoritative-copy paragraph + screenshots
  tests/        # Claude-maintained; defines what each stub must do
```

`seed.py`, `crud.py` and `queries.py` start as stubs (function signatures + docstrings that raise
`NotImplementedError`). Run the tests from this folder with `.venv/Scripts/python -m pytest`. Every
test fails until its function is written. Firestore tests use the real project with your sign-in,
but each one writes to its own `test_price_events_<random>` collection and deletes it afterwards. They
skip when no credentials are present, and they are not part of CI (`pytest.ini` scopes them here).

## Runtime + credentials

- Real Firebase project, driven by the `firebase-admin` Python SDK (more screen-reader-friendly
  than the console; use the console only for screenshots).
- **Firebase project:** `chinook-power-g5` (Firestore Standard edition, `northamerica-northeast1`,
  free tier). Provisioned from the terminal with `gcloud` (see D17 in `docs/decisions.md`).
- **Credentials: Google sign-in, no key file.** The SDK uses Application Default Credentials, saved
  in your gcloud config dir (outside the repo) by a one-time browser sign-in:

  ```bash
  gcloud auth login --update-adc
  gcloud config set project chinook-power-g5
  gcloud auth application-default set-quota-project chinook-power-g5
  python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Windows path
  .venv/Scripts/python seed.py
  ```

  Initialize with `firebase_admin.initialize_app(options={"projectId": "chinook-power-g5"})`.
  Teammates need an IAM grant on the project (e.g. `roles/datastore.user`) before this works under
  their own sign-in.
- **Fallback (not used):** a downloaded service-account key via `GOOGLE_APPLICATION_CREDENTIALS`.
  If anyone ever uses one, never commit it; the repo gitignores `**/serviceAccountKey.json` and
  `**/*-firebase-adminsdk-*.json` as a backstop.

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
