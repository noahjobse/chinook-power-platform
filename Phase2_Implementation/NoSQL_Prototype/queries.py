"""The two required Firestore queries.

Stub: Melody writes the logic. Tests in tests/test_queries.py describe what each must return.
"""


def price_spikes(db, collection: str, threshold: float) -> list[dict]:
    """Query 1 (filter + ordering): events with pool_price_cad_mwh >= threshold, highest price
    first."""
    raise NotImplementedError


def count_provisional(db, collection: str) -> int:
    """Query 2 (aggregate count): how many events have meta.provisional == True, counted by
    Firestore (an aggregation query), not by fetching the documents."""
    raise NotImplementedError
