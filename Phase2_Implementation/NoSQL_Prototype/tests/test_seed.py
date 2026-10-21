"""seed.py: document shape (pure, no Firestore) and the 50-document floor."""
from seed import make_event, seed

REQUIRED_KEYS = {"market", "pool_price_cad_mwh", "ts", "forecast", "meta"}


def test_make_event_has_required_fields():
    missing = REQUIRED_KEYS - make_event(0).keys()
    assert not missing, f"make_event(0) is missing {missing}"


def test_make_event_has_nested_array_and_map():
    event = make_event(0)
    assert isinstance(event["forecast"], list) and event["forecast"], "forecast must be a non-empty list"
    assert isinstance(event["meta"], dict) and event["meta"], "meta must be a non-empty map"


def test_make_event_is_deterministic():
    assert make_event(7) == make_event(7)


def test_make_event_varies_by_index():
    assert make_event(0) != make_event(1)


def test_make_event_has_both_provisional_values():
    # count_provisional is only a meaningful demo if some events are provisional and some are not
    values = {make_event(i)["meta"].get("provisional") for i in range(60)}
    assert {True, False} <= values


def test_seed_writes_at_least_50_documents(db, collection):
    written = seed(db, collection)
    stored = len(list(db.collection(collection).stream()))
    assert written == stored
    assert stored >= 50, f"rubric needs at least 50 documents, got {stored}"


def test_seed_stores_what_make_event_builds(db, collection):
    seed(db, collection, n=3)
    prices = sorted(d.to_dict()["pool_price_cad_mwh"] for d in db.collection(collection).stream())
    assert prices == sorted(make_event(i)["pool_price_cad_mwh"] for i in range(3))
