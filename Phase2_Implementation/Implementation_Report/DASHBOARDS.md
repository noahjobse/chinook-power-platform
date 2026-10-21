# Dashboards and business insights

_Owner: Altesse._ Two Grafana dashboards built on query #5 (gross margin per site per month) and
view #7 (active contract per site). How to run them: [`../../grafana/README.md`](../../grafana/README.md).
Design decisions: [`../../docs/decisions.md`](../../docs/decisions.md) D18.

All figures are for the Phase 2 sample data (700 sites, calendar year 2025, synthetic), in Canadian
dollars, at the **assumed flat wholesale price of $50/MWh** used by query #5 unless stated otherwise.

## 1. The dashboards

### Historical margin

![Historical margin dashboard at $50/MWh](screenshots/dashboard_margin.png)

- **Filters:** wholesale price (a fixed list of $0 to $999.99, the AESO price cap), segment, plan
  type, and the time range.
- **Headline figures:** revenue, wholesale cost, gross margin, margin %, volume, margin per MWh.
- **Charts:** monthly margin stacked by plan type; monthly revenue vs wholesale cost; margin per MWh
  by rate plan (red when a plan loses money); monthly consumption by segment.
- **Tables:** the 10 lowest- and highest-margin sites.

### Exposure

![Exposure dashboard](screenshots/dashboard_exposure.png)

- **Current book (view #7):** sites on fixed vs floating plans today, plus a table of sites and
  contracts per rate plan.
- **Exposure figures:** share of volume on fixed plans, the fixed book's break-even pool price, the
  fixed volume exposed, and the margin lost per +$10/MWh.
- **What-if curve:** gross margin (fixed, floating, total) if the wholesale price had been a flat
  $0 to $300/MWh.
- **Shape:** monthly volume by plan type, average load by hour of day, and volume share by rate plan.

### Implementation notes

- **Speed:** query #5 scans all ~6.1M readings (~3 s), too slow to re-run for every panel. The
  dashboards read a pre-aggregate (`mv_site_month_usage`) through `dash_margin_detail(p)`, which
  applies any wholesale price `p` in about 10 ms.
- **Matches #5:** with one flat price this gives exactly query #5's rows. A test checks this at five
  prices.
- **Safety:** Grafana connects with a read-only login. The wholesale price is chosen from a fixed
  list rather than typed, so no free text reaches the SQL.

## 2. Insights

**1. The floating book earns most of the margin on less than half the volume.** Floating plans carry
46.7% of the energy (13,497 of 28,930 MWh) but earn 85.5% of the gross margin ($133,616 of
$156,261). Fixed plans carry 53.3% of the volume for $22,645.

**2. One plan loses money, and the fixed book barely breaks even.**
- *Fixed 45* bills $45/MWh against a $50 wholesale cost, so it loses $5 on every MWh: $28,467 in
  2025 across 152 sites. It is the bottom of every lowest-margin-sites list.
- *Fixed 52* earns $2/MWh and *Fixed 58* earns $8/MWh.
- Weighted by volume, the fixed book's average price is **$51.47/MWh**. Any average pool price above
  that turns the whole fixed book negative.

**3. The fixed book is highly sensitive to the pool price.**
- The book has 15,433 MWh on fixed prices, so every **+$10/MWh** in the average pool price removes
  **$154,335** of margin. That is almost the year's entire gross margin ($156,261).
- Floating plans are unaffected until a collar binds: *Float +12 collared* caps at $200/MWh, so above
  a $188 pool price it starts losing too.
- The AESO average pool price was **$43.68/MWh in 2025** and **$62.78/MWh in 2024**
  ([AESO 2025 Annual Market Statistics](https://www.aeso.ca/assets/Annual-Market-Stats-2025.pdf)).
  Applied to this book as flat prices (what-if curve), 2025's average would give a total margin of
  about **$253,800**, and 2024's average a **loss of about $41,000**. The difference is entirely the
  fixed book.

**4. Small commercial is where the money is.** The small-commercial segment draws 70.7% of the volume
and earns 75.0% of the margin ($117,132). Its floating sites alone earn $101,221. The top
margin-earning sites are all small-commercial sites on *Float +12 collared*.

**5. Exposure peaks in winter.** Load is heating-driven: December to February carries 32.1% of
the fixed-plan volume. Winter is also when Alberta's system load peaks (12,785 MW in 2025, AESO).

## 3. Recommendations

1. **Reprice or close Fixed 45.** It is below wholesale cost at $50 and at the 2024 average. Move
   renewing customers to Fixed 52 or 58, or to a floating plan.
2. **Hedge the fixed book.** With ~15,400 MWh/year sold at fixed prices, a forward purchase covering
   that volume would lock the margin the fixed prices were set for. The what-if curve shows the
   unhedged downside.
3. **Price new fixed plans against a forward curve, not last year's average.** A fixed price only a
   few dollars above the expected pool price (as with Fixed 52) leaves no buffer for one bad year.
4. **Watch the collar.** *Float +12 collared* turns loss-making above a $188/MWh pool price. That is
   rare as an annual average, but common in single hours.
5. **Ingest the AESO hourly pool price next.** All of the above uses one flat price.

## 4. Limits of this analysis

- **Flat price, no shape risk.** The real pool price is hourly and tends to be highest when demand
  is highest (winter evenings). Fixed-plan customers use more at exactly those hours, so their true
  wholesale cost is above the flat average. These figures therefore *understate* the fixed book's
  risk.
- **Synthetic data.** The volumes come from the synthetic generator, not real customers.
- **The hourly profile is shown in UTC.** The generator applies its daily load shape to UTC hours
  instead of Alberta time, so the hour-of-day chart is labelled UTC. A fix in the generator would
  move it to local time.
- **"Today" vs 2025.** View #7 reports the book as of today; the margin figures cover 2025. All
  contracts in the sample data are open-ended from 2025-01-01, so the two agree.
