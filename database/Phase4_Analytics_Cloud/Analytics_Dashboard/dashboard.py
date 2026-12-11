"""Phase 4 analytics dashboard (owner: Altesse): Plotly visuals over the `warehouse` schema.

Reads only warehouse.* tables, so it runs against the local warehouse or the Neon copy alike.
The connection string comes from the environment, never from the code:

    export DATABASE_URL=postgresql://chinook:chinook@localhost:5433/chinook   # local
    export DATABASE_URL="$NEON_URL"                                            # or Neon (.env)
    python Analytics_Dashboard/dashboard.py            # writes dashboard.html + screenshots/*.png
    python Analytics_Dashboard/dashboard.py --no-images  # HTML only (PNG export needs Chrome)

Dependencies: Analytics_Dashboard/requirements.txt. All money is CAD at the assumed flat
$50/MWh wholesale price (query #5's rule, see Warehouse_Schema/README.md).
"""
from __future__ import annotations

import argparse
import os
from decimal import Decimal
from pathlib import Path

import plotly.graph_objects as go
import psycopg
from plotly.subplots import make_subplots

HERE = Path(__file__).resolve().parent
FIXED, FLOATING = "#3B6FB6", "#E8862A"          # plan-type colours, used consistently
LOSS, GAIN = "#C0392B", "#2E8B57"
FONT = dict(family="Inter, Helvetica, Arial, sans-serif", size=13)

Q_KPIS = """
SELECT sum(revenue), sum(wholesale_cost), sum(gross_margin),
       sum(gross_margin) / nullif(sum(revenue), 0), sum(consumption_mwh),
       count(DISTINCT site_key), min(date_key), max(date_key)
FROM warehouse.fact_site_day
"""
Q_PLAN = """
SELECT p.plan_name, p.plan_type, count(DISTINCT f.site_key) AS sites,
       sum(f.consumption_mwh) AS mwh, sum(f.gross_margin) AS margin,
       sum(f.gross_margin) / nullif(sum(f.consumption_mwh), 0) AS margin_per_mwh
FROM warehouse.fact_site_day f
JOIN warehouse.dim_rate_plan p USING (rate_plan_key)
GROUP BY p.plan_name, p.plan_type
ORDER BY margin_per_mwh
"""
Q_MONTH = """
SELECT d.year, d.month, d.month_name, p.plan_type,
       sum(f.gross_margin) AS margin, sum(f.consumption_mwh) AS mwh
FROM warehouse.fact_site_day f
JOIN warehouse.dim_date d USING (date_key)
JOIN warehouse.dim_rate_plan p USING (rate_plan_key)
GROUP BY d.year, d.month, d.month_name, p.plan_type
ORDER BY d.year, d.month, p.plan_type
"""
Q_WEEKDAY = """
SELECT g.segment_code, g.segment_description, d.month, d.day_of_week, d.day_name,
       avg(f.consumption_mwh) * 1000 AS avg_kwh_per_site_day
FROM warehouse.fact_site_day f
JOIN warehouse.dim_date d USING (date_key)
JOIN warehouse.dim_segment g USING (segment_key)
GROUP BY g.segment_code, g.segment_description, d.month, d.day_of_week, d.day_name
ORDER BY g.segment_code, d.month, d.day_of_week
"""
Q_SEGMENT = """
SELECT g.segment_description, p.plan_type, count(DISTINCT f.site_key) AS sites,
       sum(f.consumption_mwh) AS mwh, sum(f.gross_margin) AS margin,
       sum(f.gross_margin) / nullif(sum(f.consumption_mwh), 0) AS margin_per_mwh
FROM warehouse.fact_site_day f
JOIN warehouse.dim_segment g USING (segment_key)
JOIN warehouse.dim_rate_plan p USING (rate_plan_key)
GROUP BY g.segment_description, p.plan_type
ORDER BY g.segment_description, p.plan_type
"""
Q_WINTER_FIXED = """
SELECT sum(f.consumption_mwh) FILTER (WHERE d.season = 'WINTER'),
       sum(f.gross_margin)    FILTER (WHERE d.season = 'WINTER'),
       sum(f.consumption_mwh)
FROM warehouse.fact_site_day f
JOIN warehouse.dim_date d USING (date_key)
JOIN warehouse.dim_rate_plan p USING (rate_plan_key)
WHERE p.plan_type = 'FIXED'
"""


def fetch(cur, sql):
    cur.execute(sql)
    return [tuple(float(v) if isinstance(v, Decimal) else v for v in row) for row in cur.fetchall()]


def money(x: float) -> str:
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def style(fig: go.Figure, title: str, subtitle: str, height: int = 430) -> go.Figure:
    fig.update_layout(
        title=dict(text=f"<b>{title}</b><br><span style='font-size:12px;color:#555'>{subtitle}</span>",
                   x=0.01, xanchor="left"),
        template="plotly_white", font=FONT, height=height, margin=dict(l=60, r=30, t=90, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
    )
    return fig


def kpi_figure(k) -> go.Figure:
    revenue, cost, margin, pct, mwh, sites, d0, d1 = k
    fig = make_subplots(rows=1, cols=5, specs=[[{"type": "indicator"}] * 5])
    cells = [("Revenue", revenue, "$", ",.0f"), ("Wholesale cost", cost, "$", ",.0f"),
             ("Gross margin", margin, "$", ",.0f"), ("Margin %", pct * 100, "", ".1f"),
             ("Volume (MWh)", mwh, "", ",.0f")]
    for i, (name, val, prefix, fmt) in enumerate(cells, start=1):
        fig.add_trace(go.Indicator(
            mode="number", value=val, title={"text": name},
            number={"prefix": prefix, "suffix": "%" if name == "Margin %" else "", "valueformat": fmt},
        ), row=1, col=i)
    period = f"{str(d0)[:4]}-{str(d0)[4:6]}-{str(d0)[6:]} to {str(d1)[:4]}-{str(d1)[4:6]}-{str(d1)[6:]}"
    return style(fig, "Portfolio KPIs",
                 f"{sites} sites, {period}, wholesale at a flat $50/MWh", height=230)


def plan_figure(rows) -> go.Figure:
    names = [f"{r[0]} ({r[2]} sites)" for r in rows]
    per = [r[5] for r in rows]
    fig = go.Figure(go.Bar(
        x=per, y=names, orientation="h",
        marker_color=[LOSS if v < 0 else GAIN for v in per],
        text=[f"{'-' if v < 0 else ''}${abs(v):,.2f}/MWh · {money(r[4])}" for v, r in zip(per, rows)],
        textposition=["inside" if v < 0 else "outside" for v in per], insidetextanchor="middle",
        insidetextfont=dict(color="white"), cliponaxis=False,
        hovertemplate="%{y}<br>margin per MWh %{x:$,.2f}<extra></extra>",
    ))
    fig.add_vline(x=0, line_color="#333", line_width=1)
    fig.update_xaxes(title="Gross margin per MWh (CAD)", tickprefix="$", zeroline=False,
                     range=[min(min(per) * 2.2, -1), max(per) * 1.6])
    return style(fig, "1. Margin per MWh by rate plan",
                 "Which plans make or lose money on each MWh sold. Label: margin per MWh and total for the year")


def month_figure(rows) -> go.Figure:
    months = []
    by_type: dict[str, list[float]] = {"FIXED": [], "FLOATING": []}
    for year, month, name, ptype, margin, _ in rows:
        label = f"{name[:3]} {year}"
        if label not in months:
            months.append(label)
        by_type[ptype].append(margin)
    fig = go.Figure([
        go.Bar(name="Fixed plans", x=months, y=by_type["FIXED"], marker_color=FIXED,
               hovertemplate="%{x}<br>fixed %{y:$,.0f}<extra></extra>"),
        go.Bar(name="Floating plans", x=months, y=by_type["FLOATING"], marker_color=FLOATING,
               hovertemplate="%{x}<br>floating %{y:$,.0f}<extra></extra>"),
    ])
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title="Gross margin (CAD)", tickprefix="$", tickformat=",.0f")
    return style(fig, "2. Monthly gross margin by plan type",
                 "Floating plans earn most of the margin every month; both peak in winter with volume")


def weekday_figure(rows) -> go.Figure:
    segments = list(dict.fromkeys((r[0], r[1]) for r in rows))
    days = list(dict.fromkeys(r[4][:3] for r in sorted(rows, key=lambda r: r[3])))
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig = make_subplots(rows=1, cols=len(segments), subplot_titles=[s[1] for s in segments],
                        horizontal_spacing=0.16)
    for i, (code, _) in enumerate(segments, start=1):
        grid = {(r[2], r[3]): r[5] for r in rows if r[0] == code}
        z = [[grid.get((m, d)) for m in range(1, 13)] for d in range(1, 8)]
        fig.add_trace(go.Heatmap(
            z=z, x=month_names, y=days, colorscale="YlOrRd",
            colorbar=dict(title="kWh/site<br>/day", x=0.42 if i == 1 else 1.0, len=0.9, thickness=14),
            hovertemplate="%{y}, %{x}<br>%{z:,.1f} kWh per site per day<extra></extra>",
        ), row=1, col=i)
        fig.update_yaxes(autorange="reversed", row=1, col=i)
    return style(fig, "3. Average daily consumption by day of week and month",
                 "Small-commercial load halves on weekends while homes use slightly more; both peak in winter",
                 height=420)


def segment_figure(rows) -> go.Figure:
    segs = list(dict.fromkeys(r[0] for r in rows))
    fig = go.Figure()
    for ptype, colour, label in (("FIXED", FIXED, "Fixed plans"), ("FLOATING", FLOATING, "Floating plans")):
        vals = {r[0]: r for r in rows if r[1] == ptype}
        fig.add_trace(go.Bar(
            name=label, x=segs, y=[vals[s][5] for s in segs], marker_color=colour,
            text=[f"${vals[s][5]:,.2f}/MWh<br>{vals[s][2]} sites · {money(vals[s][4])}" for s in segs],
            textposition="outside", cliponaxis=False,
            hovertemplate="%{x}<br>" + label + " %{y:$,.2f}/MWh<extra></extra>",
        ))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Gross margin per MWh (CAD)", tickprefix="$", rangemode="tozero")
    return style(fig, "4. Margin per MWh by segment and plan type",
                 "A floating-plan MWh earns about six times a fixed-plan MWh in both segments")


def build(cur):
    k = fetch(cur, Q_KPIS)[0]
    plans = fetch(cur, Q_PLAN)
    figs = {
        "kpis": kpi_figure(k),
        "margin_by_plan": plan_figure(plans),
        "monthly_margin": month_figure(fetch(cur, Q_MONTH)),
        "weekday_heatmap": weekday_figure(fetch(cur, Q_WEEKDAY)),
        "segment_plan": segment_figure(fetch(cur, Q_SEGMENT)),
    }
    winter_mwh, winter_margin, fixed_mwh = fetch(cur, Q_WINTER_FIXED)[0]
    f45 = next(p for p in plans if p[0] == "Fixed 45")
    f52 = next(p for p in plans if p[0] == "Fixed 52")
    facts = {
        "fixed45_mwh": f45[3], "fixed45_margin": f45[4], "fixed45_sites": f45[2],
        "fixed52_per_mwh": f52[5],
        "reprice_gain": f45[3] * f52[5] - f45[4],
        "winter_fixed_mwh": winter_mwh, "winter_fixed_margin": winter_margin,
        "winter_loss_per_10": winter_mwh * 10, "fixed_mwh": fixed_mwh,
    }
    return figs, facts


def page(figs: dict[str, go.Figure], facts: dict) -> str:
    html = [fig.to_html(full_html=False, include_plotlyjs=("cdn" if i == 0 else False))
            for i, fig in enumerate(figs.values())]
    recs = f"""
<h2>Recommendations</h2>
<ol>
<li><b>Reprice or retire Fixed 45.</b> It loses {money(-abs(facts['fixed45_margin']))} a year on
{facts['fixed45_mwh']:,.0f} MWh across {facts['fixed45_sites']} sites, because it sells below the $50 wholesale
cost. Moving those customers to Fixed 52 terms (${facts['fixed52_per_mwh']:,.2f}/MWh) at renewal turns that into
a gain: about <b>{money(facts['reprice_gain'])}</b> more margin a year.</li>
<li><b>Hedge the fixed book's winter volume.</b> Fixed plans sell {facts['winter_fixed_mwh']:,.0f} MWh in
Dec-Feb for only {money(facts['winter_fixed_margin'])} of margin. Every $10/MWh the winter pool price rises above
$50 costs about <b>{money(facts['winter_loss_per_10'])}</b>, more than that whole margin. Buying forward
cover for the winter fixed volume protects it.</li>
<li><b>Grow floating plans in small commercial.</b> A floating MWh earns about six times a fixed MWh
(chart 4), and small-commercial sites draw ten times a home's load, so each conversion moves margin
the most.</li>
</ol>"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chinook Power margin dashboard</title>
<style>body{{font-family:Inter,Helvetica,Arial,sans-serif;max-width:1150px;margin:24px auto;padding:0 16px;color:#222;background:#fff}}
h1{{margin-bottom:4px}} p.sub{{color:#555;margin-top:0}} .card{{border:1px solid #e3e3e3;border-radius:8px;margin:18px 0;padding:6px}}
li{{margin-bottom:8px;line-height:1.45}}</style></head><body>
<h1>Chinook Power: margin dashboard</h1>
<p class="sub">Source: <code>warehouse.fact_site_day</code> (one row per site per day). Money in CAD; wholesale at a
flat $50/MWh because the AESO pool price is not ingested yet.</p>
{''.join(f'<div class="card">{h}</div>' for h in html)}
{recs}
</body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--no-images", action="store_true", help="skip PNG export (needs Chrome)")
    args = ap.parse_args()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("Set DATABASE_URL (local warehouse or $NEON_URL); see the docstring.")

    with psycopg.connect(url) as conn, conn.cursor() as cur:
        figs, facts = build(cur)

    out = Path(args.out)
    (out / "dashboard.html").write_text(page(figs, facts), encoding="utf-8")
    print(f"wrote {out / 'dashboard.html'}")
    if not args.no_images:
        shots = out / "screenshots"
        shots.mkdir(exist_ok=True)
        for name, fig in figs.items():
            fig.write_image(shots / f"{name}.png", width=1100, height=fig.layout.height or 430, scale=2)
        print(f"wrote {len(figs)} PNGs to {shots}")
    for k, v in facts.items():
        print(f"  {k}: {v:,.2f}")


if __name__ == "__main__":
    main()
