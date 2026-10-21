"""Generate and write the AESO price-event documents to Firestore.

Each document is one hourly AESO pool-price poll as it arrived: the price, a short forecast array,
and a nested metadata map. The payload shape changes partway through the series (schema_version 2
adds a nested `demand` map), which is the kind of drift a document store absorbs without a migration.

Prices are stored as Firestore doubles rounded to cents; Firestore has no decimal type. PostgreSQL
holds the authoritative NUMERIC price series, so these raw payloads are never used for money math.
"""
import datetime as dt
import random

COLLECTION = "price_events"
PROJECT_ID = "chinook-power-g5"

START = dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc)
SCHEMA_V2_FROM = 30  # events from this index on carry the v2 payload shape
FORECAST_HOURS = 4
SPIKE_CHANCE = 0.08
PROVISIONAL_CHANCE = 0.3
PRICE_CAP = 999.99  # AESO pool price cap, CAD/MWh
ALBERTA_UTC_OFFSET = dt.timedelta(hours=-6)  # MDT; the whole series falls before the Nov 1 switch


def _price(rng: random.Random, hour: int) -> float:
    base = 45 + 25 * (1 if 7 <= hour <= 21 else 0)  # cheaper overnight, dearer in the day (Alberta time)
    if rng.random() < SPIKE_CHANCE:
        return round(rng.uniform(250, PRICE_CAP), 2)
    return round(max(0.0, rng.gauss(base, 12)), 2)


def make_event(i: int) -> dict:
    """Build the i-th price-event payload. Pure (no Firestore) and deterministic: the same i
    always returns the same dict. Must include `market`, `pool_price_cad_mwh`, `ts`, a
    `forecast` list, and a nested `meta` map (see README "Document shape")."""
    rng = random.Random(f"aeso-{i}")
    ts = START + dt.timedelta(hours=i)
    price = _price(rng, (ts + ALBERTA_UTC_OFFSET).hour)
    v2 = i >= SCHEMA_V2_FROM

    event = {
        "market": "AESO",
        "pool_price_cad_mwh": price,
        "ts": ts,
        "forecast": [
            round(min(PRICE_CAP, max(0.0, price * rng.uniform(0.85, 1.2))), 2)
            for _ in range(FORECAST_HOURS)
        ],
        "meta": {
            "source": "AESO pool price report",
            "interval_min": 60,
            "provisional": rng.random() < PROVISIONAL_CHANCE,
            "schema_version": 2 if v2 else 1,
        },
    }
    if v2:
        event["demand"] = {
            "ail_mw": round(rng.uniform(9000, 12500), 1),  # Alberta Internal Load
            "reserve_margin_pct": round(rng.uniform(5, 25), 1),
        }
    return event


def event_id(event: dict) -> str:
    """Document id from market + hour, e.g. AESO-2026100100, so re-seeding overwrites instead of
    duplicating."""
    return f"{event['market']}-{event['ts']:%Y%m%d%H}"


def seed(db, collection: str = COLLECTION, n: int = 60) -> int:
    """Write n events (make_event(0) .. make_event(n - 1)) to `collection`. Return how many
    were written."""
    col = db.collection(collection)
    batch = db.batch()
    for i in range(n):
        event = make_event(i)
        batch.set(col.document(event_id(event)), event)
        if (i + 1) % 500 == 0:  # Firestore caps a batch at 500 writes
            batch.commit()
            batch = db.batch()
    batch.commit()
    return n


if __name__ == "__main__":
    import firebase_admin
    from firebase_admin import firestore

    firebase_admin.initialize_app(options={"projectId": PROJECT_ID})
    print(f"wrote {seed(firestore.client())} documents to {COLLECTION}")
