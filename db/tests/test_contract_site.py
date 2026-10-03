"""Behavioural tests for the contract<->site M:N link and its overlap guard."""
import psycopg
import pytest


def _seed_site(cur):
    cur.execute(
        "INSERT INTO customer (legal_name, customer_type) VALUES ('t','RESIDENTIAL') RETURNING customer_id"
    )
    cid = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO site (customer_id, segment_code, street, city, postal_code) "
        "VALUES (%s,'RES','x','Calgary','T2X 1X1') RETURNING site_id",
        (cid,),
    )
    return cur.fetchone()[0]


def _new_contract(cur):
    cur.execute(
        "INSERT INTO rate_plan (plan_type, plan_name, effective_from) "
        "VALUES ('FIXED','p','2024-01-01') RETURNING rate_plan_id"
    )
    rid = cur.fetchone()[0]
    cur.execute(
        "INSERT INTO contract (contract_number, rate_plan_id, start_date) "
        "VALUES (%s,%s,'2024-01-01') RETURNING contract_id",
        (f"C-{rid}", rid),
    )
    return cur.fetchone()[0]


def test_overlapping_contract_periods_for_a_site_rejected(cur):
    sid = _seed_site(cur)
    c1, c2 = _new_contract(cur), _new_contract(cur)
    cur.execute(
        "INSERT INTO contract_site (contract_id, site_id, start_date, end_date) "
        "VALUES (%s,%s,'2024-01-01','2024-07-01')",
        (c1, sid),
    )
    with pytest.raises(psycopg.errors.ExclusionViolation):
        cur.execute(
            "INSERT INTO contract_site (contract_id, site_id, start_date, end_date) "
            "VALUES (%s,%s,'2024-06-01','2024-12-01')",
            (c2, sid),
        )


def test_adjacent_half_open_periods_allowed(cur):
    """End of one period == start of the next: half-open [) means no overlap, so it's allowed."""
    sid = _seed_site(cur)
    c1, c2 = _new_contract(cur), _new_contract(cur)
    cur.execute(
        "INSERT INTO contract_site (contract_id, site_id, start_date, end_date) "
        "VALUES (%s,%s,'2024-01-01','2024-07-01')",
        (c1, sid),
    )
    cur.execute(
        "INSERT INTO contract_site (contract_id, site_id, start_date, end_date) "
        "VALUES (%s,%s,'2024-07-01',NULL)",
        (c2, sid),
    )


def test_contract_site_requires_real_site(cur):
    c = _new_contract(cur)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        cur.execute(
            "INSERT INTO contract_site (contract_id, site_id, start_date) VALUES (%s, 999999, '2024-01-01')",
            (c,),
        )


def test_contract_has_no_site_id_column(cur):
    """The old 1:M contract.site_id link was replaced by contract_site."""
    cur.execute(
        "SELECT 1 FROM information_schema.columns "
        "WHERE table_name='contract' AND column_name='site_id'"
    )
    assert cur.fetchone() is None
