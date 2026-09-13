import os

import psycopg
import pytest


def _dsn() -> str:
    return (
        f"host={os.environ.get('PGHOST', 'localhost')} "
        f"port={os.environ.get('PGPORT', '5432')} "
        f"user={os.environ.get('PGUSER', 'chinook')} "
        f"password={os.environ.get('PGPASSWORD', 'chinook')} "
        f"dbname={os.environ.get('PGDATABASE', 'chinook')}"
    )


@pytest.fixture(scope="session")
def conn():
    with psycopg.connect(_dsn()) as c:
        yield c


@pytest.fixture
def cur(conn):
    """A cursor whose writes are always rolled back, so tests never persist data."""
    with conn.transaction(force_rollback=True):
        with conn.cursor() as c:
            yield c
