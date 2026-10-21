"""Generate and write the AESO price-event documents to Firestore.

Stub: Melody writes the logic. Tests in tests/test_seed.py describe what each function must do.
"""
COLLECTION = "price_events"
PROJECT_ID = "chinook-power-g5"


def make_event(i: int) -> dict:
    """Build the i-th price-event payload. Pure (no Firestore) and deterministic: the same i
    always returns the same dict. Must include `market`, `pool_price_cad_mwh`, `ts`, a
    `forecast` list, and a nested `meta` map (see README "Document shape")."""
    raise NotImplementedError


def seed(db, collection: str = COLLECTION, n: int = 60) -> int:
    """Write n events (make_event(0) .. make_event(n - 1)) to `collection`. Return how many
    were written."""
    raise NotImplementedError


if __name__ == "__main__":
    import firebase_admin
    from firebase_admin import firestore

    firebase_admin.initialize_app(options={"projectId": PROJECT_ID})
    print(f"wrote {seed(firestore.client())} documents to {COLLECTION}")
