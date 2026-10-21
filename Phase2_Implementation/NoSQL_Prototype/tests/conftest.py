"""Fixtures for the Firestore prototype tests.

Tests that need Firestore talk to the real project (chinook-power-g5) using your Google sign-in
(Application Default Credentials). Each test gets its own throwaway collection, deleted afterwards,
so the real `price_events` data is never touched. Without credentials those tests are skipped.
"""
import uuid

import pytest

from seed import PROJECT_ID


@pytest.fixture(scope="session")
def db():
    import firebase_admin
    import google.auth
    from firebase_admin import firestore

    try:
        google.auth.default()
    except google.auth.exceptions.DefaultCredentialsError:
        pytest.skip("no Google credentials: run `gcloud auth login --update-adc`")
    try:
        firebase_admin.get_app()
    except ValueError:
        firebase_admin.initialize_app(options={"projectId": PROJECT_ID})
    return firestore.client()


@pytest.fixture
def collection(db):
    name = f"test_price_events_{uuid.uuid4().hex[:8]}"
    yield name
    db.recursive_delete(db.collection(name))
