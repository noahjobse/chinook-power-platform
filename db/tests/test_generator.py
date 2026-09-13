"""Pure generator tests: no database, just the deterministic profile + master shapes."""
import datetime as dt

import numpy as np

from db.synthetic import generate as g


def test_time_index_length():
    idx = g.build_time_index(dt.date(2024, 1, 1), dt.date(2025, 1, 1))
    assert len(idx) == 8784  # 2024 is a leap year -> 366 * 24


def test_profile_non_negative_and_sized():
    idx = g.build_time_index(dt.date(2023, 1, 1), dt.date(2024, 1, 1))
    for seg in g.SEGMENTS:
        p = g.segment_profile(seg, idx)
        assert len(p) == len(idx)
        assert (p >= 0).all()


def test_res_winter_exceeds_summer():
    """Alberta load is winter-heating dominated -> Dec/Jan/Feb > Jun/Jul/Aug."""
    idx = g.build_time_index(dt.date(2023, 1, 1), dt.date(2024, 1, 1))
    p = g.segment_profile("RES", idx)
    months = np.array([t.month for t in idx])
    assert p[np.isin(months, [12, 1, 2])].mean() > p[np.isin(months, [6, 7, 8])].mean()


def test_commercial_weekday_exceeds_weekend():
    idx = g.build_time_index(dt.date(2024, 1, 1), dt.date(2024, 2, 1))
    p = g.segment_profile("SML_COMM", idx)
    wd = np.array([t.weekday() for t in idx])
    assert p[wd < 5].mean() > p[wd >= 5].mean()


def test_master_shapes_and_valid_plan_refs():
    m = g.generate_master(50, seed=1, start_date=dt.date(2024, 1, 1))
    assert len(m.sites) == 50
    assert len(m.meters) == 50
    assert 1 <= len(m.customers) <= 50
    plan_ids = {rp[0] for rp in g.RATE_PLANS}
    # contract tuple: (contract_id, contract_number, site_id, rate_plan_id, ...)
    assert all(c[3] in plan_ids for c in m.contracts)
