"""The dashboard objects must reproduce query #5 exactly, at any wholesale price."""
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
QUERY_05 = ROOT / "Phase2_Implementation/Query_Portfolio/05_gross_margin_per_site_month.sql"

PRICES = ["0", "43.68", "50", "190", "999.99"]


def _query_05(price: str) -> str:
    sql = QUERY_05.read_text()
    assert "50.00::numeric AS wholesale_price" in sql, "query #5's price constant moved; update this test"
    sql = sql.replace("50.00::numeric AS wholesale_price", f"{price}::numeric AS wholesale_price")
    return sql.strip().rstrip(";").replace("ORDER BY site_id, month", "")


@pytest.mark.parametrize("price", PRICES)
def test_margin_function_matches_query_05(dash, price):
    ids = list(dash.sites.values())
    dash.cur.execute(f"SELECT * FROM ({_query_05(price)}) q WHERE site_id = ANY(%s) ORDER BY 1, 3, 4", (ids,))
    expected = dash.cur.fetchall()
    dash.cur.execute(
        "SELECT * FROM dash_margin_site_month(%s::numeric) WHERE site_id = ANY(%s) ORDER BY 1, 3, 4",
        (price, ids),
    )
    assert dash.cur.fetchall() == expected
    assert len(expected) == 6  # steady x2 months, switch x2 plan types, refix x1 (merged), gap x1


def test_collar_cap_binds(dash):
    """At $190 the collared plan would bill 190 + 12 = 202, so the $200 cap applies: margin $10/MWh."""
    dash.cur.execute(
        "SELECT plan_type, consumption_mwh, gross_margin FROM dash_margin_site_month(190) "
        "WHERE site_id = %s AND plan_type = 'FLOATING'",
        (dash.sites["switch"],),
    )
    _, mwh, margin = dash.cur.fetchone()
    exact = Decimal("16") * 24 * Decimal("0.012345")  # Jan 16-31 inclusive, hourly
    assert mwh == exact.quantize(Decimal("0.001"))
    assert margin == (exact * 10).quantize(Decimal("0.01"))


def test_unbilled_readings_excluded(dash):
    """Readings before any coverage period are not attributed to a plan (same as query #5)."""
    dash.cur.execute("SELECT consumption_mwh FROM mv_site_month_usage WHERE site_id = %s", (dash.sites["gap"],))
    assert dash.cur.fetchall() == [(Decimal("3") * 24 * Decimal("0.002000"),)]  # Jan 2-4 only


def test_hourly_and_monthly_aggregates_agree(dash):
    """Both materialized views attribute every reading the same way, so their totals match."""
    dash.cur.execute(
        "SELECT (SELECT SUM(consumption_mwh) FROM mv_site_month_usage), "
        "       (SELECT SUM(consumption_mwh) FROM mv_plan_hour_usage)")
    monthly, hourly = dash.cur.fetchone()
    assert monthly == hourly
    dash.cur.execute("SELECT count(*) FROM mv_plan_hour_usage WHERE utc_hour NOT BETWEEN 0 AND 23")
    assert dash.cur.fetchone()[0] == 0
