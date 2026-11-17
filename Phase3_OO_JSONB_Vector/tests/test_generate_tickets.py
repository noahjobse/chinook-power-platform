"""Data-quality checks on the Phase 3 ticket generator (pure Python, no database)."""
import importlib.util
import json
import random
import re
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "generate_tickets", Path(__file__).resolve().parents[1] / "Embeddings" / "generate_tickets.py"
)
gt = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(gt)

# Stand-in ids: 50 customers, each with one site and one meter.
CUSTOMERS = list(range(1, 51))
SITES = {c: [1000 + c] for c in CUSTOMERS}
METERS = {c: [2000 + c] for c in CUSTOMERS}


def _tickets(n=2500, seed=42):
    rng = random.Random(seed)
    return [gt.make_ticket(rng, CUSTOMERS, SITES, METERS) for _ in range(n)]


def test_deterministic_for_a_seed():
    assert _tickets(200) == _tickets(200)


def test_bodies_are_varied_not_a_handful_of_templates():
    bodies = [t["body"] for t in _tickets()]
    assert len(set(bodies)) / len(bodies) > 0.7  # was 113 / 2500 before bodies were composed


def test_no_unfilled_slots_and_within_model_limit():
    for t in _tickets():
        assert "{" not in t["body"] and "}" not in t["body"], t["body"]
        assert 40 <= len(t["body"]) <= 600  # ~58 tokens max; all-MiniLM-L6-v2 reads 256


def test_invoice_in_text_matches_invoice_ref():
    for t in _tickets():
        if t["ticket_type"] != "BILLING":
            assert t["invoice_ref"] == ""
            continue
        cited = re.findall(r"INV-\d{5}", t["body"])
        assert all(c == t["invoice_ref"] for c in cited), (cited, t["invoice_ref"])


def test_subtype_fields_follow_the_text():
    for t in _tickets():
        theme = json.loads(t["details"])["theme"]
        if t["ticket_type"] == "OUTAGE":
            assert (t["outage_cause"] == "STORM") == (theme == "storm")
        if t["ticket_type"] == "METER":
            assert t["reading_issue"] == theme.upper()


def test_every_theme_has_details_and_varied_phrasings():
    for ttype, themes in gt.THEMES.items():
        for theme, bank in themes.items():
            assert theme in gt.DETAILS, theme
            assert len(bank) >= 4, (ttype, theme)
