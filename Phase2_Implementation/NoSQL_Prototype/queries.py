"""The two required Firestore queries.

Run as a script to print both against the real `price_events` collection.
"""
from google.cloud.firestore_v1 import Query
from google.cloud.firestore_v1.base_query import FieldFilter


def price_spikes(db, collection: str, threshold: float) -> list[dict]:
    """Query 1 (filter + ordering): events with pool_price_cad_mwh >= threshold, highest price
    first. Inequality and ordering are on the same field, so no composite index is needed."""
    query = (
        db.collection(collection)
        .where(filter=FieldFilter("pool_price_cad_mwh", ">=", threshold))
        .order_by("pool_price_cad_mwh", direction=Query.DESCENDING)
    )
    return [snap.to_dict() for snap in query.stream()]


def count_provisional(db, collection: str) -> int:
    """Query 2 (aggregate count): how many events have meta.provisional == True, counted by
    Firestore (an aggregation query), not by fetching the documents."""
    query = db.collection(collection).where(filter=FieldFilter("meta.provisional", "==", True))
    return int(query.count().get()[0][0].value)


if __name__ == "__main__":
    import firebase_admin
    from firebase_admin import firestore

    from seed import COLLECTION, PROJECT_ID

    firebase_admin.initialize_app(options={"projectId": PROJECT_ID})
    db = firestore.client()

    threshold = 100.0
    spikes = price_spikes(db, COLLECTION, threshold)
    print(f"Query 1: events at or above ${threshold:.2f}/MWh, highest first ({len(spikes)} found)")
    for e in spikes:
        print(f"  {e['ts']:%Y-%m-%d %H:%M} UTC  ${e['pool_price_cad_mwh']:.2f}")
    print(f"Query 2: provisional events (aggregate count): {count_provisional(db, COLLECTION)}")
