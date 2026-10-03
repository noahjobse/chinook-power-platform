"""Integrity tests for the customer RESIDENTIAL / COMMERCIAL specialization (CTI)."""
import psycopg
import pytest


def _make_customer(cur, ctype):
    cur.execute(
        "INSERT INTO customer (legal_name, customer_type) VALUES (%s,%s) RETURNING customer_id",
        (f"{ctype} test", ctype),
    )
    return cur.fetchone()[0]


def test_commercial_child_attaches_to_commercial_parent(cur):
    cid = _make_customer(cur, "COMMERCIAL")
    cur.execute(
        "INSERT INTO commercial_customer (customer_id, business_number) VALUES (%s,'123456789RT0001')",
        (cid,),
    )


def test_disjointness_residential_child_on_commercial_parent_rejected(cur):
    """The composite (customer_id, customer_type) FK makes this structurally impossible."""
    cid = _make_customer(cur, "COMMERCIAL")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        cur.execute("INSERT INTO residential_customer (customer_id) VALUES (%s)", (cid,))


def test_bad_customer_type_rejected(cur):
    with pytest.raises(psycopg.errors.CheckViolation):
        cur.execute("INSERT INTO customer (legal_name, customer_type) VALUES ('x','WEIRD')")


def test_duplicate_business_number_rejected(cur):
    c1, c2 = _make_customer(cur, "COMMERCIAL"), _make_customer(cur, "COMMERCIAL")
    cur.execute("INSERT INTO commercial_customer (customer_id, business_number) VALUES (%s,'999RT0001')", (c1,))
    with pytest.raises(psycopg.errors.UniqueViolation):
        cur.execute("INSERT INTO commercial_customer (customer_id, business_number) VALUES (%s,'999RT0001')", (c2,))
