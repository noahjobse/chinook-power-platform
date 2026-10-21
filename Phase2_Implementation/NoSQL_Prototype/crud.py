"""One create / read / update / delete demonstration each, on the price-event collection.

Stub: Melody writes the logic. Tests in tests/test_crud.py describe what each function must do.
"""


def create_event(db, collection: str, event: dict) -> str:
    """Add `event` as a new document. Return its document id."""
    raise NotImplementedError


def read_event(db, collection: str, doc_id: str) -> dict | None:
    """Return the document's fields as a dict, or None if it does not exist."""
    raise NotImplementedError


def update_event(db, collection: str, doc_id: str, changes: dict) -> None:
    """Merge `changes` into the existing document (other fields stay as they were)."""
    raise NotImplementedError


def delete_event(db, collection: str, doc_id: str) -> None:
    """Delete the document."""
    raise NotImplementedError
