"""Phase 2 scale floor: the chosen graded seed must clear the 100-row floor on every major
entity, including the smaller `commercial_customer` subtype. Pure (no database): asserts on the
deterministic master-data generator at the Phase 2 scale (700 sites, seed 42).
"""
import datetime as dt

from db.synthetic import generate as g

PHASE2_SITES = 700
PHASE2_SEED = 42


def test_phase2_scale_clears_100_row_floor():
    m = g.generate_master(PHASE2_SITES, seed=PHASE2_SEED, start_date=dt.date(2025, 1, 1))
    counts = {
        "customer": len(m.customers),
        "residential_customer": len(m.residential),
        "commercial_customer": len(m.commercial),
        "site": len(m.sites),
        "meter": len(m.meters),
        "contract": len(m.contracts),
        "contract_site": len(m.contract_sites),
    }
    under = {k: v for k, v in counts.items() if v < 100}
    assert not under, f"major entities under the 100-row floor at the Phase 2 scale: {under}"
