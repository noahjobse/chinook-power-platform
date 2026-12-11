import psycopg
import pytest

TABLES = [
    "segment", "customer", "residential_customer", "commercial_customer",
    "site", "meter",
    "rate_plan", "fixed_rate_plan", "floating_rate_plan",
    "contract", "contract_site", "meter_reading",
    "contract_document",
]


def test_all_tables_exist(cur):
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
    present = {r[0] for r in cur.fetchall()}
    missing = [t for t in TABLES if t not in present]
    assert not missing, f"missing tables: {missing}"


@pytest.mark.parametrize("table,col", [
    ("fixed_rate_plan", "price_per_mwh"),
    ("floating_rate_plan", "adder_per_mwh"),
    ("meter_reading", "consumption_mwh"),
])
def test_money_and_volume_are_numeric_not_float(cur, table, col):
    cur.execute(
        "SELECT data_type FROM information_schema.columns WHERE table_name=%s AND column_name=%s",
        (table, col),
    )
    assert cur.fetchone()[0] == "numeric"


def test_segment_seed_present(cur):
    cur.execute("SELECT segment_code FROM segment")
    assert {r[0] for r in cur.fetchall()} >= {"RES", "SML_COMM"}


def test_contract_document_doc_is_jsonb(cur):
    cur.execute(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name='contract_document' AND column_name='doc'"
    )
    assert cur.fetchone()[0] == "jsonb"


def test_contract_document_has_gin_index(cur):
    cur.execute("SELECT indexdef FROM pg_indexes WHERE tablename='contract_document'")
    defs = " ".join(r[0] for r in cur.fetchall()).lower()
    assert "gin" in defs and "doc" in defs


def test_site_customer_fk_enforced(cur):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        cur.execute(
            "INSERT INTO site (customer_id, segment_code, street, city, postal_code) "
            "VALUES (999999, 'RES', 'x', 'Calgary', 'T2X 1X1')"
        )
