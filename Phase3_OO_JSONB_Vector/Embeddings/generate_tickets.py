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

# Themed phrase banks. A body is composed as  [opener] + core + [detail] + [closer]:
#   - core    : one of several phrasings of the theme's issue (what a search should match on),
#   - detail  : an optional theme-specific follow-up sentence,
#   - opener / closer : optional generic lines shared by every theme (realistic noise that a
#               search must look past).
# Several sub-themes per type share vocabulary (bill, meter, fee, power), so a search such as
# "disputed high winter bill" has near-miss neighbours and precision@5 is a real test. The
# composition keeps exact-duplicate bodies rare (see the data review in the README).
THEMES: dict[str, dict[str, list[str]]] = {
    "BILLING": {
        "high_bill": [
            "My {month} bill is almost double last year and I do not understand why it jumped so much.",
            "The amount owing this month looks far too high for a house our size, please review the charges.",
            "Why has my power bill spiked over the winter when nothing changed in how we use electricity?",
            "This bill of ${amount} is way more than we normally pay and I think something is wrong.",
            "Our electricity bill for {month} is ridiculous, we were away for two weeks and it still went up.",
            "I cannot afford a bill this expensive, it is triple what we paid last {month}.",
        ],
        "disputed_charge": [
            "There is a charge on invoice {inv} I never agreed to and I want it removed.",
            "I am disputing the administration fee on invoice {inv}, it was not disclosed.",
            "Invoice {inv} bills me for a site I no longer occupy, the charge is wrong.",
            "Please remove the ${amount} service fee on invoice {inv}, I did not sign up for it.",
            "I was billed twice for the same period on invoice {inv} and want a refund of the duplicate.",
        ],
        "autopay": [
            "My pre-authorized payment failed this month and now I have a late fee, please reverse it.",
            "Autopay did not come out on the usual date and I was charged interest, can you fix this.",
            "I set up automatic payments but the account still shows overdue.",
            "The automatic withdrawal bounced even though there was money in my account, and now there is a penalty.",
            "Why was I charged a late payment fee when my bank shows the autopay went through?",
        ],
        "rate_confusion": [
            "I am on a floating rate and want to understand how the monthly price is calculated.",
            "Can you explain the difference between my fixed plan and the floating option?",
            "My rate seems to have changed without notice, what plan am I actually on?",
            "What is the price per kWh on my contract and when does the fixed term end?",
            "I would like to switch from the floating rate to a fixed rate plan.",
        ],
        "move_final": [
            "I moved out last month and need a final bill for the old address.",
            "Please close the account at my previous site and send the final statement.",
            "We sold the house on {month} 1st, please stop service and send the closing bill.",
            "I am moving to a new address and need to transfer my account there.",
        ],
    },
    "OUTAGE": {
        "full_outage": [
            "The power has been completely out at our site since this morning, when will it be back?",
            "We have no electricity at all and need an estimated restoration time urgently.",
            "Total blackout here, the whole building lost power about an hour ago.",
            "Our entire street has been without power for {n} hours now.",
            "Everything went dark at the shop and we cannot open, when is power being restored?",
        ],
        "flicker": [
            "The lights keep flickering and dimming throughout the day, is there a fault on the line?",
            "Power keeps dropping for a few seconds at a time, several times an hour.",
            "Our appliances keep resetting because the voltage seems to dip and come back.",
            "There are brownouts every evening, the lights go dim and the fridge clicks off.",
        ],
        "storm": [
            "After last night's storm a line is down near our property and we have no power.",
            "High winds knocked out our service, there is a tree on the wire.",
            "The snowstorm brought down a power line on our road and we have been out since.",
            "Lightning hit the pole outside and now the house has no electricity.",
            "Ice on the lines snapped the service drop during the storm, the whole block is dark.",
        ],
        "partial": [
            "Half of our site has power but the other half is dead, something is wrong.",
            "Only some circuits are working after the outage this afternoon.",
            "The power came back but the garage and the back rooms are still out.",
            "One phase seems to be down, the furnace runs but the lights in the warehouse do not.",
        ],
    },
    "METER": {
        "not_read": [
            "My meter has not been read for two cycles and the bill is just an estimate.",
            "Nobody has read our meter, the statement says estimated again this month.",
            "It has been {n} months of estimated bills, when will someone actually read the meter?",
            "The bill keeps saying estimated reading, nobody has come to check the meter since {month}.",
        ],
        "wrong_reading": [
            "The meter reading on my bill is way higher than what the meter actually shows.",
            "My statement reading does not match the number on the physical meter.",
            "I took a photo of the meter and it shows a much lower reading than the one you billed.",
            "The reading on the invoice went backwards from last month, the numbers cannot be right.",
        ],
        "install": [
            "I would like to request a smart meter installation at my site.",
            "When can a technician come to replace the old meter with a new one?",
            "Can you upgrade us to a smart meter so we can see our hourly usage?",
            "We need a new meter installed for the addition we built on the property.",
        ],
        "access": [
            "The meter reader could not get access to the meter, it is behind a locked gate.",
            "Please note the meter is in the back yard and the dog needs to be put away first.",
            "The meter is inside the basement, please call ahead so someone can let the reader in.",
            "Your reader left a card saying they could not reach the meter, the gate code is at the office.",
        ],
    },
}

# Optional theme-specific follow-up sentences.
DETAILS: dict[str, list[str]] = {
    "high_bill": ["We heat with natural gas so electricity use should be low.",
                  "Our usage history online looks flat, only the bill went up.",
                  "Last year the same month was about half this amount."],
    "disputed_charge": ["I have attached a copy of the invoice.", "Nobody explained this fee when I signed up.",
                        "Please send a corrected invoice."],
    "autopay": ["My bank confirmed the payment left my account.", "This has happened twice now.",
                "I would like the fee waived since it was not my fault."],
    "rate_confusion": ["The website does not explain it clearly.", "My neighbour pays a different rate.",
                       "I want to make sure I am on the cheapest plan."],
    "move_final": ["My forwarding address is on file.", "The new owners will set up their own account.",
                   "Please send the final statement by email."],
    "full_outage": ["We have a medical device that needs power.", "The outage map does not show our area.",
                    "Our neighbours are out too."],
    "flicker": ["It is worse when the furnace starts.", "It started about a week ago.",
                "Other houses on the street have noticed it as well."],
    "storm": ["Please send a crew as soon as it is safe.", "The wire is sparking on the ground.",
              "We have kept everyone away from the line."],
    "partial": ["The breaker panel looks fine.", "An electrician said the problem is on your side of the meter.",
                "It has been like this since the crew left."],
    "not_read": ["The estimates are much higher than our real usage.", "The meter is easy to reach by the driveway.",
                 "I want an actual reading before I pay."],
    "wrong_reading": ["I can send the photo if that helps.", "I think the meter may be faulty.",
                      "Please send someone to verify the reading."],
    "install": ["Any weekday morning works for us.", "Is there a cost for the new meter?",
                "Please confirm the appointment by email."],
    "access": ["Someone is home after four every day.", "Please do not estimate the bill because of this.",
               "Call me and I will meet the reader."],
}

OPENERS = ["Hello,", "Hi there.", "Good morning,", "To whom it may concern,",
           "I have been a customer for {n} years.", "Second time contacting you about this.",
           "Quick question.", "This is urgent."]
CLOSERS = ["Thanks.", "Please call me back.", "Thank you for your help.", "I look forward to your reply.",
           "Please respond as soon as possible.", "Regards.", "Email is the best way to reach me."]

MONTHS = ["January", "February", "March", "November", "December", "July", "August"]


def compose_body(rng: random.Random, theme: str, core_bank: list[str], inv: str) -> str:
    """One ticket body: [opener] core [detail] [closer], with the slots filled in."""
    slots = {"month": rng.choice(MONTHS), "inv": inv, "amount": f"{rng.randint(180, 1400)}",
             "n": rng.randint(2, 12)}
    parts = []
    if rng.random() < 0.55:
        parts.append(rng.choice(OPENERS))
    parts.append(rng.choice(core_bank))
    if rng.random() < 0.6:
        parts.append(rng.choice(DETAILS[theme]))
    if rng.random() < 0.5:
        parts.append(rng.choice(CLOSERS))
    return " ".join(parts).format(**slots)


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
    inv = f"INV-{rng.randint(10000, 99999)}"     # quoted in the body AND stored in invoice_ref
    body = compose_body(rng, theme, THEMES[ttype][theme], inv)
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
        row["invoice_ref"] = inv
    elif ttype == "OUTAGE":
        csites = sites.get(cid)
        row["affected_site_id"] = rng.choice(csites) if csites else ""
        # the cause follows what the ticket says: a storm ticket is a STORM outage
        row["outage_cause"] = "STORM" if theme == "storm" else rng.choice(["EQUIPMENT", "PLANNED", "UNKNOWN"])
    elif ttype == "METER":
        cmeters = meters.get(cid)
        row["meter_id"] = rng.choice(cmeters) if cmeters else ""
        row["reading_issue"] = theme.upper()   # not_read -> NOT_READ, install -> INSTALL, ...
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
