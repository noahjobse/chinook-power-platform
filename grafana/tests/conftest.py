"""Fixtures for the dashboard tests.

`dash` builds a small, hand-checkable dataset plus the dashboard objects
(view #7, grafana/sql/dashboard_objects.sql) inside one transaction that is rolled
back at the end of the session, so nothing persists. Tests that need numbers filter to
the fixture sites (`dash.sites`), so any data already loaded in the database is ignored.
"""
import os
from dataclasses import dataclass
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[2]
VIEW_07 = ROOT / "Phase2_Implementation/Query_Portfolio/07_view_active_contract_site.sql"
QUERY_05 = ROOT / "Phase2_Implementation/Query_Portfolio/05_gross_margin_per_site_month.sql"
DASH_OBJECTS = ROOT / "grafana/sql/dashboard_objects.sql"


def _dsn() -> str:
    return (
        f"host={os.environ.get('PGHOST', 'localhost')} "
        f"port={os.environ.get('PGPORT', '5432')} "
        f"user={os.environ.get('PGUSER', 'chinook')} "
        f"password={os.environ.get('PGPASSWORD', 'chinook')} "
        f"dbname={os.environ.get('PGDATABASE', 'chinook')}"
    )


@dataclass
class DashDB:
    cur: psycopg.Cursor
    sites: dict  # name -> site_id


def _id(cur, sql, params=()):
    cur.execute(sql + " RETURNING *", params)
    return cur.fetchone()[0]


def _plan(cur, plan_type, name, price=None, adder=None, floor=None, cap=None):
    rid = _id(cur, "INSERT INTO rate_plan (plan_type, plan_name, effective_from) VALUES (%s,%s,'2024-01-01')",
              (plan_type, name))
    if plan_type == "FIXED":
        cur.execute("INSERT INTO fixed_rate_plan (rate_plan_id, price_per_mwh) VALUES (%s,%s)", (rid, price))
    else:
        cur.execute("INSERT INTO floating_rate_plan (rate_plan_id, adder_per_mwh, floor_per_mwh, cap_per_mwh) "
                    "VALUES (%s,%s,%s,%s)", (rid, adder, floor, cap))
    return rid


def _site(cur, segment):
    cid = _id(cur, "INSERT INTO customer (legal_name, customer_type) VALUES ('dash test','RESIDENTIAL')")
    sid = _id(cur, "INSERT INTO site (customer_id, segment_code, street, city, postal_code) "
                   "VALUES (%s,%s,'1 Test St','Calgary','T2X 1X1')", (cid, segment))
    mid = _id(cur, "INSERT INTO meter (site_id, meter_serial, install_date) VALUES (%s,%s,'2024-01-01')",
              (sid, f"DASH-TEST-{sid}"))
    return sid, mid


def _cover(cur, site_id, rate_plan_id, start, end):
    cid = _id(cur, "INSERT INTO contract (contract_number, rate_plan_id, start_date) VALUES (%s,%s,%s)",
              (f"DASH-{site_id}-{start}", rate_plan_id, start))
    cur.execute("INSERT INTO contract_site (contract_id, site_id, start_date, end_date) VALUES (%s,%s,%s,%s)",
                (cid, site_id, start, end))


def _readings(cur, meter_id, start, end, mwh):
    cur.execute(
        "INSERT INTO meter_reading (meter_id, reading_ts, consumption_mwh) "
        "SELECT %s, ts, %s FROM generate_series(%s::timestamptz, %s::timestamptz - interval '1 hour', "
        "interval '1 hour') ts",
        (meter_id, mwh, start, end),
    )


@pytest.fixture(scope="session")
def dash():
    with psycopg.connect(_dsn()) as conn:
        with conn.transaction(force_rollback=True):
            with conn.cursor() as cur:
                cur.execute("SET TIME ZONE 'UTC'")
                fixed45 = _plan(cur, "FIXED", "T Fixed 45", price=45)
                fixed52 = _plan(cur, "FIXED", "T Fixed 52", price=52)
                collared = _plan(cur, "FLOATING", "T Float +12 collared", adder=12, floor=0, cap=200)
                plain = _plan(cur, "FLOATING", "T Float +8", adder=8)

                sites = {}
                # steady: one fixed plan all of Jan-Feb 2024
                sites["steady"], m = _site(cur, "RES")
                _cover(cur, sites["steady"], fixed45, "2024-01-01", None)
                _readings(cur, m, "2024-01-01", "2024-03-01", "0.001500")
                # switch: fixed -> collared floating mid-January (two plan types in one month)
                sites["switch"], m = _site(cur, "SML_COMM")
                _cover(cur, sites["switch"], fixed45, "2024-01-01", "2024-01-16")
                _cover(cur, sites["switch"], collared, "2024-01-16", None)
                _readings(cur, m, "2024-01-01", "2024-02-01", "0.012345")
                # same type twice in a month: Fixed 45 -> Fixed 52 (query #5 merges these rows)
                sites["refix"], m = _site(cur, "SML_COMM")
                _cover(cur, sites["refix"], fixed45, "2024-01-01", "2024-01-20")
                _cover(cur, sites["refix"], fixed52, "2024-01-20", None)
                _readings(cur, m, "2024-01-01", "2024-02-01", "0.010000")
                # gap: readings start before coverage, so the first day is unbilled
                sites["gap"], m = _site(cur, "RES")
                _cover(cur, sites["gap"], plain, "2024-01-02", None)
                _readings(cur, m, "2024-01-01", "2024-01-05", "0.002000")

                cur.execute(VIEW_07.read_text())
                cur.execute(DASH_OBJECTS.read_text())
                yield DashDB(cur=cur, sites=sites)
