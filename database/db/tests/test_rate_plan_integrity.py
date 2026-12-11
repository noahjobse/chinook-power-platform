import psycopg
import pytest


def _make_rate_plan(cur, plan_type):
    cur.execute(
        "INSERT INTO rate_plan (plan_type, plan_name, effective_from) "
        "VALUES (%s, %s, '2024-01-01') RETURNING rate_plan_id",
        (plan_type, f"{plan_type} test"),
    )
    return cur.fetchone()[0]


def test_fixed_child_attaches_to_fixed_parent(cur):
    rid = _make_rate_plan(cur, "FIXED")
    cur.execute("INSERT INTO fixed_rate_plan (rate_plan_id, price_per_mwh) VALUES (%s, 50.00)", (rid,))


def test_disjointness_floating_child_on_fixed_parent_rejected(cur):
    """The composite (rate_plan_id, plan_type) FK makes this structurally impossible."""
    rid = _make_rate_plan(cur, "FIXED")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        cur.execute("INSERT INTO floating_rate_plan (rate_plan_id, adder_per_mwh) VALUES (%s, 8.00)", (rid,))


def test_negative_fixed_price_rejected(cur):
    rid = _make_rate_plan(cur, "FIXED")
    with pytest.raises(psycopg.errors.CheckViolation):
        cur.execute("INSERT INTO fixed_rate_plan (rate_plan_id, price_per_mwh) VALUES (%s, -1)", (rid,))


def test_floating_collar_cap_below_floor_rejected(cur):
    rid = _make_rate_plan(cur, "FLOATING")
    with pytest.raises(psycopg.errors.CheckViolation):
        cur.execute(
            "INSERT INTO floating_rate_plan (rate_plan_id, adder_per_mwh, floor_per_mwh, cap_per_mwh) "
            "VALUES (%s, 10, 100, 50)",
            (rid,),
        )


def test_bad_plan_type_rejected(cur):
    with pytest.raises(psycopg.errors.CheckViolation):
        cur.execute(
            "INSERT INTO rate_plan (plan_type, plan_name, effective_from) VALUES ('WEIRD','x','2024-01-01')"
        )
