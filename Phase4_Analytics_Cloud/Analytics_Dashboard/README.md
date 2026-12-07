# Analytics dashboard

_Owner: Altesse._ [`dashboard.py`](dashboard.py) reads only the `warehouse` schema (see
[`../Warehouse_Schema/README.md`](../Warehouse_Schema/README.md)) and writes
[`dashboard.html`](dashboard.html), an interactive Plotly page with hover values, plus one PNG per visual
in [`screenshots/`](screenshots/).

All figures are for 700 sites over 2025, in CAD, with wholesale at a **flat $50/MWh**. The AESO pool
price isn't ingested yet; query #5 makes the same assumption.

## Run it

    python3 -m venv .venv && .venv/bin/pip install -r Analytics_Dashboard/requirements.txt
    export DATABASE_URL=postgresql://chinook:chinook@localhost:5433/chinook   # or: export DATABASE_URL="$NEON_URL"
    .venv/bin/python Analytics_Dashboard/dashboard.py          # HTML + PNGs (PNG export uses a local Chrome)
    .venv/bin/python Analytics_Dashboard/dashboard.py --no-images

The connection string is only read from the environment. Plotly 7.2, psycopg 3.3, Kaleido 1.5.

## KPIs

![Portfolio KPIs](screenshots/kpis.png)

| Revenue | Wholesale cost | Gross margin | Margin % | Volume |
|---|---|---|---|---|
| $1,602,769 | $1,446,508 | **$156,261** | **9.7%** | 28,930 MWh |

## The visuals

### 1. Margin per MWh by rate plan

![Margin per MWh by rate plan](screenshots/margin_by_plan.png)

- **What it shows:** what each plan earns on every MWh it sells, with the plan's site count and its
  total margin for the year.
- **What stands out:** *Fixed 45* is the only plan that loses money: −$5.00/MWh, −$28,467 across
  152 sites. *Fixed 52* barely clears cost at +$2.00/MWh. The two floating plans earn their adder
  (+$8, +$12).
- **Decision it supports:** which plans to reprice, retire or stop selling.

### 2. Monthly gross margin by plan type

![Monthly gross margin by plan type](screenshots/monthly_margin.png)

- **What it shows:** margin per month, stacked fixed vs floating.
- **What stands out:**
  - Floating plans carry 46.7% of the volume but earn **85.5% of the margin** every month.
  - Margin follows volume: it peaks in December–January and bottoms out in June.
- **Decision it supports:** which plan type to promote, and when cash flow is strongest (useful for
  timing campaigns and budgeting).

### 3. Average daily consumption by day of week and month

![Average daily consumption heatmap](screenshots/weekday_heatmap.png)

- **What it shows:** average kWh per site per day, for every weekday × month, by segment. This
  drills the date hierarchy (day of week, month).
- **What stands out:**
  - Small-commercial sites use about half as much on Saturdays and Sundays as on weekdays.
  - Homes use slightly *more* at weekends.
  - Both segments peak in winter: 32.1% of the year's energy is used in December–February.
- **Decision it supports:** when load, and so wholesale-price exposure, is highest. It guides hedge
  volumes by season and scheduling of maintenance or meter work for low-load periods (summer weekends).

### 4. Margin per MWh by segment and plan type

![Margin per MWh by segment and plan type](screenshots/segment_plan.png)

- **What it shows:** margin per MWh for each segment, split by plan type, with site counts and
  totals.
- **What stands out:**
  - A floating MWh earns about **six times** a fixed MWh in both segments ($9.69–9.97 vs
    $1.31–1.54).
  - Small-commercial floating sites (67) earn $101,221, 65% of all margin.
  - A small-commercial site draws ten times a home (415 vs 41 kWh a day).
- **Decision it supports:** which customers to target. Converting a small-commercial site from
  fixed to floating moves the most margin per conversion.

## Recommendations

1. **Reprice or retire Fixed 45.**
   - *Problem:* it sells at $45/MWh against a $50 wholesale cost, losing **$28,467** a year on
     5,693 MWh across 152 sites.
   - *Action:* move those customers to Fixed 52 terms (+$2.00/MWh) at renewal.
   - *Effect:* about **+$39,853** of margin a year, a 25% increase on the portfolio's $156,261.
2. **Hedge the fixed book's winter volume.**
   - *Problem:* fixed plans sell 4,953 MWh in December–February for only $7,272 of margin. Every
     $10/MWh the winter pool price rises above $50 costs about **$49,527**, nearly seven times that
     margin.
   - *Action:* buy forward cover for the winter fixed volume before the season.
3. **Grow floating plans in small commercial.**
   - *Problem:* small-commercial fixed sites earn $1.54/MWh against $9.97/MWh on floating.
   - *Action:* target the 68 fixed-plan small-commercial sites for conversion. Each converted site
     is worth about $8.43 × 151 MWh ≈ **$1,270** a year.

## Notes

- Ratios (margin %, margin per MWh) are computed from summed measures, never by averaging daily
  ratios.
- Customer type is not used as a slice. In the synthetic data, customer type and segment were
  assigned independently, so "residential customers on small-commercial sites" would be an
  artefact, not a finding.
- The dashboard numbers reconcile with query #5, because the warehouse does
  (`Warehouse_Schema/warehouse_checks.sql`).
