"""One create / read / update / delete demonstration each, on the price-event collection.

Run as a script to demonstrate all four on the real collection: it creates one extra event, reads
it, updates it, deletes it, and prints each step, leaving the seeded data unchanged.
"""


def create_event(db, collection: str, event: dict) -> str:
    """Add `event` as a new document. Return its document id."""
    _, ref = db.collection(collection).add(event)  # Firestore generates the id
    return ref.id


def read_event(db, collection: str, doc_id: str) -> dict | None:
    """Return the document's fields as a dict, or None if it does not exist."""
    snap = db.collection(collection).document(doc_id).get()
    return snap.to_dict() if snap.exists else None


def update_event(db, collection: str, doc_id: str, changes: dict) -> None:
    """Merge `changes` into the existing document (other fields stay as they were). Dotted keys
    such as "meta.provisional" update one field inside a nested map."""
    db.collection(collection).document(doc_id).update(changes)


def delete_event(db, collection: str, doc_id: str) -> None:
    """Delete the document."""
    db.collection(collection).document(doc_id).delete()


if __name__ == "__main__":
    import datetime as dt

    import firebase_admin
    from firebase_admin import firestore

    from seed import COLLECTION, PROJECT_ID, make_event

    firebase_admin.initialize_app(options={"projectId": PROJECT_ID})
    db = firestore.client()

    event = make_event(0) | {"ts": dt.datetime.now(dt.timezone.utc), "meta": {
        **make_event(0)["meta"], "provisional": True, "source": "crud.py demo"}}
    doc_id = create_event(db, COLLECTION, event)
    print(f"CREATE  {doc_id}")
    print(f"READ    price={read_event(db, COLLECTION, doc_id)['pool_price_cad_mwh']:.2f}  "
          f"provisional={read_event(db, COLLECTION, doc_id)['meta']['provisional']}")
    update_event(db, COLLECTION, doc_id, {"pool_price_cad_mwh": 52.10, "meta.provisional": False})
    after = read_event(db, COLLECTION, doc_id)
    print(f"UPDATE  price={after['pool_price_cad_mwh']:.2f}  provisional={after['meta']['provisional']}"
          f"  source={after['meta']['source']} (untouched)")
    delete_event(db, COLLECTION, doc_id)
    print(f"DELETE  {doc_id} -> read now returns {read_event(db, COLLECTION, doc_id)}")
