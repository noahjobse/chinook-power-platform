r"""Synthetic support-ticket generator for Chinook Power, Phase 3.

Produces >= 2,000 customer support tickets across three types (BILLING, OUTAGE, METER),
each linked to a real customer (and, where it applies, a real site or meter) already in the
database. Every ticket carries:

  - a free-text ``body`` (what gets embedded for vector search), written from themed phrase
    banks so the corpus has real semantic variety (so precision@5 is meaningful, not trivial),
  - a ``details`` JSONB document with a nested ``interactions`` array (Part B),
  - the subtype columns for its type (Part A single-table inheritance).

Output is ``tickets.csv`` (one row per ticket, ``details`` as a JSON string, ``embedding``
left empty). The SQL load script \copy's this in; ``make_embeddings.py`` reads the bodies
and writes an UPDATE file that fills ``embedding``.

Deterministic: a fixed seed makes the same corpus every run. This is tooling (data only);
the ticket schema, the polymorphic logic and the Part D query are hand-written in SQL_Scripts/.

Usage:
    python generate_tickets.py --count 2500 --out tickets.csv
    # needs DATABASE_URL (same DSN the rest of the repo uses) to read existing ids.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import random

TYPES = ("BILLING", "OUTAGE", "METER")
TYPE_WEIGHTS = (0.45, 0.30, 0.25)
CHANNELS = ("phone", "email", "web", "app")
STATUSES = ("OPEN", "PENDING", "RESOLVED")

# Themed phrase banks: several distinct sub-themes per type so that a natural-language search
# (e.g. "disputed high winter bill") has both relevant and irrelevant neighbours in the corpus.
THEMES: dict[str, dict[str, list[str]]] = {
    "BILLING": {
        "high_bill": [
            "My {month} bill is almost double last year and I do not understand why it jumped so much.",
            "The amount owing this month looks far too high for a house our size, please review the charges.",
            "Why has my power bill spiked over the winter when nothing changed in how we use electricity?",
        ],
        "disputed_charge": [
            "There is a charge on invoice {inv} I never agreed to and I want it removed.",
            "I am disputing the administration fee on my latest statement, it was not disclosed.",
            "This invoice bills me for a site I no longer occupy, the charge is wrong.",
        ],
        "autopay": [
            "My pre-authorized payment failed this month and now I have a late fee, please reverse it.",
            "Autopay did not come out on the usual date and I was charged interest, can you fix this.",
            "I set up automatic payments but the account still shows overdue.",
        ],
        "rate_confusion": [
            "I am on a floating rate and want to understand how the monthly price is calculated.",
            "Can you explain the difference between my fixed plan and the floating option?",
            "My rate seems to have changed without notice, what plan am I actually on?",
        ],
        "move_final": [
            "I moved out last month and need a final bill for the old address.",
            "Please close the account at my previous site and send the final statement.",
        ],
    },
    "OUTAGE": {
        "full_outage": [
            "The power has been completely out at our site since this morning, when will it be back?",
            "We have no electricity at all and need an estimated restoration time urgently.",
            "Total blackout here, the whole building lost power about an hour ago.",
        ],
        "flicker": [
            "The lights keep flickering and dimming throughout the day, is there a fault on the line?",
            "Power keeps dropping for a few seconds at a time, several times an hour.",
        ],
        "storm": [
            "After last night's storm a line is down near our property and we have no power.",
            "High winds knocked out our service, there is a tree on the wire.",
        ],
        "partial": [
            "Half of our site has power but the other half is dead, something is wrong.",
            "Only some circuits are working after the outage this afternoon.",
        ],
    },
    "METER": {
        "not_read": [
            "My meter has not been read for two cycles and the bill is just an estimate.",
            "Nobody has read our meter, the statement says estimated again this month.",
        ],
        "wrong_reading": [
            "The meter reading on my bill is way higher than what the meter actually shows.",
            "My statement reading does not match the number on the physical meter.",
        ],
        "install": [
            "I would like to request a smart meter installation at my site.",
            "When can a technician come to replace the old meter with a new one?",
        ],
        "access": [
            "The meter reader could not get access to the meter, it is behind a locked gate.",
            "Please note the meter is in the back yard and the dog needs to be put away first.",
        ],
    },
}

MONTHS = ["January", "February", "March", "November", "December", "July", "August"]


def _dsn() -> str:
    return os.environ.get("DATABASE_URL", "postgresql://chinook:chinook@localhost:5432/chinook")


def _load_ids(dsn: str) -> tuple[list[int], dict[int, list[int]], dict[int, list[int]]]:
    """Return (customer_ids, sites_by_customer, meters_by_customer) from the live DB."""
    import psycopg  # lazy import so unit tests of the pure phrase logic need no driver

    customers: list[int] = []
    sites: dict[int, list[int]] = {}
    meters: dict[int, list[int]] = {}
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT customer_id FROM customer ORDER BY customer_id")
        customers = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT customer_id, site_id FROM site")
        for cid, sid in cur.fetchall():
            sites.setdefault(cid, []).append(sid)
        cur.execute("SELECT s.customer_id, m.meter_id FROM meter m JOIN site s ON s.site_id = m.site_id")
        for cid, mid in cur.fetchall():
            meters.setdefault(cid, []).append(mid)
    if not customers:
        raise SystemExit("No customers found. Load the Phase 2 seed first (db/synthetic/generate.py).")
    return customers, sites, meters


def _interactions(rng: random.Random, opened: dt.datetime, status: str) -> list[dict]:
    """A nested array of agent/customer touches -> the JSONB nested-array requirement (Part B)."""
    n = rng.randint(1, 4)
    out = []
    t = opened
    for i in range(n):
        t = t + dt.timedelta(hours=rng.randint(1, 48))
        out.append({
            "seq": i + 1,
            "by": rng.choice(["customer", "agent"]),
            "channel": rng.choice(CHANNELS),
            "at": t.isoformat(timespec="minutes"),
        })
    return out


def make_ticket(rng: random.Random, customers, sites, meters) -> dict:
    ttype = rng.choices(TYPES, weights=TYPE_WEIGHTS, k=1)[0]
    theme = rng.choice(list(THEMES[ttype].keys()))
    body = rng.choice(THEMES[ttype][theme]).format(
        month=rng.choice(MONTHS), inv=f"INV-{rng.randint(10000, 99999)}"
    )
    # pick a customer that can satisfy the subtype's FK (OUTAGE needs a site, METER a meter)
    if ttype == "OUTAGE":
        cid = rng.choice(list(sites))
    elif ttype == "METER":
        cid = rng.choice(list(meters))
    else:
        cid = rng.choice(customers)
    opened = dt.datetime(2026, 1, 1) + dt.timedelta(days=rng.randint(0, 300), hours=rng.randint(0, 23))
    status = rng.choices(STATUSES, weights=(0.3, 0.2, 0.5), k=1)[0]
    resolved = (opened + dt.timedelta(days=rng.randint(1, 10))) if status == "RESOLVED" else None

    details = {
        "channel": rng.choice(CHANNELS),
        "theme": theme,
        "tags": rng.sample(["urgent", "callback", "escalated", "vip", "repeat"], k=rng.randint(0, 2)),
        "interactions": _interactions(rng, opened, status),
    }

    row = {
        "ticket_type": ttype,
        "customer_id": cid,
        "status": status,
        "subject": f"{theme.replace('_', ' ').title()} ({ttype.title()})",
        "body": body,
        "details": json.dumps(details),
        "opened_at": opened.isoformat(timespec="minutes"),
        "resolved_at": resolved.isoformat(timespec="minutes") if resolved else "",
        # subtype columns (only the ones for this type are set; the rest stay empty / NULL)
        "disputed_amount": "", "invoice_ref": "",
        "affected_site_id": "", "outage_cause": "",
        "meter_id": "", "reading_issue": "",
        "embedding": "",  # filled by make_embeddings.py
    }
    if ttype == "BILLING":
        row["disputed_amount"] = f"{rng.uniform(40, 900):.2f}" if theme == "disputed_charge" else f"{rng.uniform(0, 400):.2f}"
        row["invoice_ref"] = f"INV-{rng.randint(10000, 99999)}"
    elif ttype == "OUTAGE":
        csites = sites.get(cid)
        row["affected_site_id"] = rng.choice(csites) if csites else ""
        row["outage_cause"] = rng.choice(["STORM", "EQUIPMENT", "PLANNED", "UNKNOWN"])
    elif ttype == "METER":
        cmeters = meters.get(cid)
        row["meter_id"] = rng.choice(cmeters) if cmeters else ""
        row["reading_issue"] = rng.choice(["NOT_READ", "WRONG_READING", "INSTALL", "ACCESS"])
    return row


FIELDS = ["ticket_type", "customer_id", "status", "subject", "body", "details",
          "opened_at", "resolved_at", "disputed_amount", "invoice_ref",
          "affected_site_id", "outage_cause", "meter_id", "reading_issue", "embedding"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="tickets.csv")
    ap.add_argument("--dsn", default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    customers, sites, meters = _load_ids(args.dsn or _dsn())
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for _ in range(args.count):
            w.writerow(make_ticket(rng, customers, sites, meters))
    print(f"wrote {args.count} tickets -> {args.out}")


if __name__ == "__main__":
    main()
