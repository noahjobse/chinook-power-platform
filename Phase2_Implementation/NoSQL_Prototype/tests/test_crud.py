"""crud.py: create, read, update, delete round trip against a throwaway collection."""
from crud import create_event, delete_event, read_event, update_event
from seed import make_event


def test_create_then_read_returns_same_fields(db, collection):
    event = make_event(0)
    doc_id = create_event(db, collection, event)
    assert read_event(db, collection, doc_id)["pool_price_cad_mwh"] == event["pool_price_cad_mwh"]


def test_create_returns_distinct_ids(db, collection):
    assert create_event(db, collection, make_event(0)) != create_event(db, collection, make_event(1))


def test_read_missing_returns_none(db, collection):
    assert read_event(db, collection, "does-not-exist") is None


def test_update_changes_only_given_fields(db, collection):
    event = make_event(0)
    doc_id = create_event(db, collection, event)
    update_event(db, collection, doc_id, {"pool_price_cad_mwh": 999.99})
    after = read_event(db, collection, doc_id)
    assert after["pool_price_cad_mwh"] == 999.99
    assert after["market"] == event["market"]
    assert after["forecast"] == event["forecast"]


def test_delete_removes_document(db, collection):
    doc_id = create_event(db, collection, make_event(0))
    delete_event(db, collection, doc_id)
    assert read_event(db, collection, doc_id) is None


def test_update_nested_field_keeps_siblings(db, collection):
    event = make_event(0)
    doc_id = create_event(db, collection, event)
    update_event(db, collection, doc_id, {"meta.provisional": not event["meta"]["provisional"]})
    meta = read_event(db, collection, doc_id)["meta"]
    assert meta["provisional"] is not event["meta"]["provisional"]
    assert meta["source"] == event["meta"]["source"]
