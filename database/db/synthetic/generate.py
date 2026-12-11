"""Synthetic customer + interval consumption generator for Chinook Power.

Produces master data (customers + subtypes, sites, meters, rate plans, contracts and the
contract_site links) and hourly ``meter_reading`` rows with a realistic shape: per-segment
daily and weekly profiles modulated by an Alberta-like seasonal temperature curve
(winter-heating dominated).

This is v1: the temperature curve is synthetic. Calibrating segment profiles against the
real AESO Alberta Internal Load is a follow-up once ingestion lands (see ingestion/README.md).

The deterministic profile functions are pure and unit-tested without a database; ``load``
is the side-effecting path that streams rows into PostgreSQL via COPY.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from dataclasses import dataclass, field

import numpy as np

SEGMENTS = ("RES", "SML_COMM")
SEG_WEIGHTS = (0.8, 0.2)
# Average hourly consumption per site (MWh). Small-commercial draws much more than a home.
SEG_BASE_MWH = {"RES": 0.0015, "SML_COMM": 0.02}

# Weather sensitivity: heating below HEAT_REF, cooling above COOL_REF (deg C).
HEAT_REF, COOL_REF = 15.0, 22.0
HEAT_COEF, COOL_COEF = 0.030, 0.015

# Fixed catalogue of rate plans every run shares (ids are stable).
RATE_PLANS = [
    # (id, plan_type, name, params)
    (1, "FIXED", "Fixed 45", {"price_per_mwh": 45.00}),
    (2, "FIXED", "Fixed 52", {"price_per_mwh": 52.00}),
    (3, "FIXED", "Fixed 58", {"price_per_mwh": 58.00}),
    (4, "FLOATING", "Float +8", {"adder_per_mwh": 8.00, "floor_per_mwh": None, "cap_per_mwh": None}),
    (5, "FLOATING", "Float +12 collared", {"adder_per_mwh": 12.00, "floor_per_mwh": 0.00, "cap_per_mwh": 200.00}),
]

# Sample NAICS industry codes assigned to commercial customers.
INDUSTRY_CODES = ("221118", "531120", "445110", "722511", "238210")
# Share of customers that are commercial (the rest are residential).
COMMERCIAL_SHARE = 0.25
# Share of multi-site customers that sign ONE portfolio contract across all their sites
# (the rest get one single-site contract per site). Exercises the contract<->site M:N.
PORTFOLIO_SHARE = 0.30


# --------------------------------------------------------------------------- #
# Deterministic profile (pure, unit-tested without a DB)
# --------------------------------------------------------------------------- #
def build_time_index(start: dt.date, end: dt.date) -> list[dt.datetime]:
    """Hourly timestamps in [start, end) as naive UTC datetimes."""
    n_hours = int((dt.datetime.combine(end, dt.time()) - dt.datetime.combine(start, dt.time())).total_seconds() // 3600)
    base = dt.datetime.combine(start, dt.time(), tzinfo=dt.timezone.utc)
    return [base + dt.timedelta(hours=h) for h in range(n_hours)]


def _temperature_c(hours: np.ndarray, weekdays: np.ndarray, doy: np.ndarray) -> np.ndarray:
    seasonal = 4.0 - 16.0 * np.cos(2 * np.pi * (doy - 15) / 365.0)   # coldest ~mid-Jan
    daily = -5.0 * np.cos(2 * np.pi * (hours - 4) / 24.0)            # coldest ~4am
    return seasonal + daily


def _daily_factor(segment: str, hours: np.ndarray) -> np.ndarray:
    if segment == "RES":
        morning = 0.5 * np.exp(-((hours - 7) ** 2) / 6.0)
        evening = 0.7 * np.exp(-((hours - 19) ** 2) / 6.0)
        return 0.6 + morning + evening
    plateau = np.where((hours >= 8) & (hours <= 18), 1.0, 0.0)
    return 0.3 + plateau


def _weekly_factor(segment: str, weekdays: np.ndarray) -> np.ndarray:
    weekend = weekdays >= 5
    if segment == "RES":
        return np.where(weekend, 1.1, 1.0)
    return np.where(weekend, 0.5, 1.0)


def segment_profile(segment: str, ts_index: list[dt.datetime]) -> np.ndarray:
    """Deterministic hourly MWh vector for a segment over ``ts_index`` (no noise)."""
    hours = np.array([t.hour for t in ts_index])
    weekdays = np.array([t.weekday() for t in ts_index])
    doy = np.array([t.timetuple().tm_yday for t in ts_index])

    temp = _temperature_c(hours, weekdays, doy)
    weather = 1.0 + HEAT_COEF * np.clip(HEAT_REF - temp, 0, None) + COOL_COEF * np.clip(temp - COOL_REF, 0, None)
    profile = SEG_BASE_MWH[segment] * _daily_factor(segment, hours) * _weekly_factor(segment, weekdays) * weather
    return np.clip(profile, 0.0, None)


# --------------------------------------------------------------------------- #
# Master data
# --------------------------------------------------------------------------- #
@dataclass
class Master:
    customers: list[tuple] = field(default_factory=list)      # (customer_id, legal_name, billing_email, customer_type)
    residential: list[tuple] = field(default_factory=list)   # (customer_id, date_of_birth, contact_phone)
    commercial: list[tuple] = field(default_factory=list)    # (customer_id, business_number, industry_code)
    sites: list[tuple] = field(default_factory=list)         # (site_id, customer_id, segment_code, street, city, province, postal, status)
    meters: list[tuple] = field(default_factory=list)        # (meter_id, site_id, meter_serial, install_date, status)
    contracts: list[tuple] = field(default_factory=list)     # (contract_id, contract_number, rate_plan_id, start_date, end_date, status)
    contract_sites: list[tuple] = field(default_factory=list)  # (contract_id, site_id, start_date, end_date)
    site_segment: dict[int, str] = field(default_factory=dict)  # meter_id -> segment


def generate_master(n_sites: int, seed: int, start_date: dt.date) -> Master:
    rng = np.random.default_rng(seed)
    n_customers = max(1, int(n_sites * 0.7))
    m = Master()

    # Customers + their (disjoint, total) subtype rows.
    for cid in range(1, n_customers + 1):
        ctype = "COMMERCIAL" if rng.random() < COMMERCIAL_SHARE else "RESIDENTIAL"
        m.customers.append((cid, f"Customer {cid:06d}", f"billing+{cid}@example.test", ctype))
        if ctype == "RESIDENTIAL":
            dob = dt.date(1950, 1, 1) + dt.timedelta(days=int(rng.integers(0, 60 * 365)))
            phone = f"403{int(rng.integers(2000000, 10000000))}"
            m.residential.append((cid, dob.isoformat(), phone))
        else:
            business_number = f"{int(rng.integers(100000000, 1000000000))}RT0001"
            industry_code = str(rng.choice(INDUSTRY_CODES))
            m.commercial.append((cid, business_number, industry_code))

    # Sites + meters, tracking which sites each customer holds.
    cust_sites: dict[int, list[int]] = {}
    for sid in range(1, n_sites + 1):
        seg = str(rng.choice(SEGMENTS, p=SEG_WEIGHTS))
        cust = int(rng.integers(1, n_customers + 1))
        postal = f"T{rng.integers(1,4)}{chr(65+int(rng.integers(0,26)))} {rng.integers(0,10)}{chr(65+int(rng.integers(0,26)))}{rng.integers(0,10)}"
        m.sites.append((sid, cust, seg, f"{rng.integers(100,9999)} Example St", "Calgary", "AB", postal, "ACTIVE"))
        # one meter per site, meter_id == site_id for simplicity
        m.meters.append((sid, sid, f"MTR-{sid:08d}", start_date.isoformat(), "ACTIVE"))
        m.site_segment[sid] = seg
        cust_sites.setdefault(cust, []).append(sid)

    # Contracts. A fraction of multi-site customers sign ONE portfolio contract covering all of
    # their sites; everyone else gets one single-site contract per site. Either way each site
    # ends up under exactly one open-ended contract, so the one-active-contract-per-site EXCLUDE
    # is trivially satisfied, while portfolio contracts give the contract<->site link real M:N rows.
    next_contract = 1
    start_iso = start_date.isoformat()
    for cust, site_ids in cust_sites.items():
        portfolio = len(site_ids) >= 2 and rng.random() < PORTFOLIO_SHARE
        if portfolio:
            cid_ = next_contract
            next_contract += 1
            plan = int(rng.integers(1, len(RATE_PLANS) + 1))
            m.contracts.append((cid_, f"C{cid_:07d}", plan, start_iso, None, "ACTIVE"))
            for sid in site_ids:
                m.contract_sites.append((cid_, sid, start_iso, None))
        else:
            for sid in site_ids:
                cid_ = next_contract
                next_contract += 1
                plan = int(rng.integers(1, len(RATE_PLANS) + 1))
                m.contracts.append((cid_, f"C{cid_:07d}", plan, start_iso, None, "ACTIVE"))
                m.contract_sites.append((cid_, sid, start_iso, None))

    return m


# --------------------------------------------------------------------------- #
# Load (side-effecting)
# --------------------------------------------------------------------------- #
def _dsn() -> str:
    return (
        f"host={os.environ.get('PGHOST','localhost')} "
        f"port={os.environ.get('PGPORT','5432')} "
        f"user={os.environ.get('PGUSER','chinook')} "
        f"password={os.environ.get('PGPASSWORD','chinook')} "
        f"dbname={os.environ.get('PGDATABASE','chinook')}"
    )


def load(sites: int, years: int, seed: int = 42, start_date: dt.date | None = None,
         dsn: str | None = None, noise_sd: float = 0.05) -> dict:
    import psycopg  # imported lazily so pure-profile tests need no driver

    start_date = start_date or dt.date(dt.date.today().year - years, 1, 1)
    end_date = dt.date(start_date.year + years, start_date.month, start_date.day)
    ts_index = build_time_index(start_date, end_date)
    profiles = {seg: segment_profile(seg, ts_index) for seg in SEGMENTS}

    m = generate_master(sites, seed, start_date)
    rng = np.random.default_rng(seed + 1)

    with psycopg.connect(dsn or _dsn()) as conn:
        with conn.cursor() as cur:
            # Supertype before subtypes (FK), and customer/site before contract links (FK).
            _copy(cur, "customer (customer_id, legal_name, billing_email, customer_type)", m.customers)
            _copy(cur, "residential_customer (customer_id, date_of_birth, contact_phone)", m.residential)
            _copy(cur, "commercial_customer (customer_id, business_number, industry_code)", m.commercial)
            _copy(cur, "site (site_id, customer_id, segment_code, street, city, province, postal_code, site_status)", m.sites)
            _copy(cur, "meter (meter_id, site_id, meter_serial, install_date, meter_status)", m.meters)
            for rid, ptype, name, params in RATE_PLANS:
                cur.execute(
                    "INSERT INTO rate_plan (rate_plan_id, plan_type, plan_name, effective_from) VALUES (%s,%s,%s,%s)",
                    (rid, ptype, name, start_date),
                )
                if ptype == "FIXED":
                    cur.execute("INSERT INTO fixed_rate_plan (rate_plan_id, price_per_mwh) VALUES (%s,%s)",
                                (rid, params["price_per_mwh"]))
                else:
                    cur.execute(
                        "INSERT INTO floating_rate_plan (rate_plan_id, adder_per_mwh, floor_per_mwh, cap_per_mwh) VALUES (%s,%s,%s,%s)",
                        (rid, params["adder_per_mwh"], params["floor_per_mwh"], params["cap_per_mwh"]),
                    )
            _copy(cur, "contract (contract_id, contract_number, rate_plan_id, start_date, end_date, contract_status)", m.contracts)
            _copy(cur, "contract_site (contract_id, site_id, start_date, end_date)", m.contract_sites)

            # Stream interval readings, one meter at a time (noise applied per meter).
            n_readings = 0
            copy_sql = "COPY meter_reading (meter_id, reading_ts, consumption_mwh) FROM STDIN"
            with cur.copy(copy_sql) as cp:
                for meter_id, _site_id, _serial, _install, _status in m.meters:
                    seg = m.site_segment[meter_id]
                    readings = profiles[seg] * (1.0 + rng.normal(0.0, noise_sd, size=len(ts_index)))
                    readings = np.clip(readings, 0.0, None)
                    for ts, mwh in zip(ts_index, readings):
                        cp.write_row((meter_id, ts, round(float(mwh), 6)))
                        n_readings += 1

            # Advance identity sequences past the explicitly-loaded ids, so a later
            # app INSERT (without an explicit id) does not collide with loaded rows.
            for tbl, col in (("customer", "customer_id"), ("site", "site_id"), ("meter", "meter_id"),
                             ("rate_plan", "rate_plan_id"), ("contract", "contract_id")):
                cur.execute(
                    f"SELECT setval(pg_get_serial_sequence(%s, %s), (SELECT max({col}) FROM {tbl}))",
                    (tbl, col),
                )
        conn.commit()

    return {"customers": len(m.customers), "sites": len(m.sites), "meters": len(m.meters),
            "contracts": len(m.contracts), "contract_sites": len(m.contract_sites),
            "readings": n_readings, "start": start_date.isoformat(), "end": end_date.isoformat()}


def _copy(cur, target: str, rows: list[tuple]) -> None:
    with cur.copy(f"COPY {target} FROM STDIN") as cp:
        for r in rows:
            cp.write_row(r)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate + load synthetic Chinook data.")
    ap.add_argument("--sites", type=int, default=500)
    ap.add_argument("--years", type=int, default=1)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    result = load(sites=args.sites, years=args.years, seed=args.seed)
    print("Loaded:", ", ".join(f"{k}={v}" for k, v in result.items()))


if __name__ == "__main__":
    main()
