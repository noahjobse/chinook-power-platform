-- Dashboard support objects for the Grafana margin + exposure dashboards.
--
-- Run once after `make load` (and again after any reload): `make grafana-setup`.
-- Idempotent: drops and rebuilds everything below. Needs v_active_contract_site
-- (Query_Portfolio/07) only for the exposure dashboard, not for these objects.
--
-- Why these exist: query #5 (gross margin per site per month) scans all ~6.1M
-- meter_reading rows and takes ~3 s. A dashboard runs it once per panel, so the
-- margin logic is split in two:
--   1. mv_site_month_usage pre-aggregates consumption per site, month and rate plan.
--      It does not depend on the wholesale price, so it is built once.
--   2. dash_margin_* apply a wholesale price to that aggregate in milliseconds.
-- While the wholesale price is a single constant (no AESO pool price yet), every
-- reading of a plan in a month has the same billed rate, so
--   SUM(consumption * rate) = rate * SUM(consumption)
-- exactly (NUMERIC arithmetic), and dash_margin_site_month(p) returns the same rows
-- as query #5 run with price p. grafana/tests/test_dashboard_objects.py checks this.
--
-- Months are UTC calendar months, matching query #5 run in a UTC session (the
-- container default), so dashboard numbers reconcile with the query portfolio.

DROP FUNCTION IF EXISTS dash_margin_site_month(numeric);
DROP FUNCTION IF EXISTS dash_margin_detail(numeric);
DROP MATERIALIZED VIEW IF EXISTS mv_site_month_usage;
DROP MATERIALIZED VIEW IF EXISTS mv_plan_hour_usage;

-- Consumption per site, UTC month and rate plan. Same attribution as query #5:
-- each reading goes to the contract_site period that contains its date.
CREATE MATERIALIZED VIEW mv_site_month_usage AS
SELECT
    s.site_id,
    s.segment_code,
    date_trunc('month', mr.reading_ts AT TIME ZONE 'UTC')::date AS month,
    rp.rate_plan_id,
    rp.plan_type,
    SUM(mr.consumption_mwh) AS consumption_mwh
FROM meter_reading mr
JOIN meter    m  ON m.meter_id = mr.meter_id
JOIN site     s  ON s.site_id  = m.site_id
JOIN contract_site cs
         ON cs.site_id = s.site_id
        AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
        AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
JOIN contract  c  ON c.contract_id  = cs.contract_id
JOIN rate_plan rp ON rp.rate_plan_id = c.rate_plan_id
GROUP BY s.site_id, s.segment_code, 3, rp.rate_plan_id, rp.plan_type;

-- Consumption per UTC day and hour of day, by plan type and segment.
-- Feeds the load-profile panel: when in the day the fixed-price volume (the volume
-- exposed to pool-price risk) is drawn. UTC, not Alberta time, because the synthetic
-- generator (db/synthetic/generate.py) applies its daily shape to UTC hours; switch to
-- 'America/Edmonton' if the generator moves to local time.
CREATE MATERIALIZED VIEW mv_plan_hour_usage AS
SELECT
    (mr.reading_ts AT TIME ZONE 'UTC')::date                 AS utc_day,
    EXTRACT(HOUR FROM mr.reading_ts AT TIME ZONE 'UTC')::int AS utc_hour,
    rp.plan_type,
    s.segment_code,
    SUM(mr.consumption_mwh) AS consumption_mwh
FROM meter_reading mr
JOIN meter    m  ON m.meter_id = mr.meter_id
JOIN site     s  ON s.site_id  = m.site_id
JOIN contract_site cs
         ON cs.site_id = s.site_id
        AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
        AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
JOIN contract  c  ON c.contract_id  = cs.contract_id
JOIN rate_plan rp ON rp.rate_plan_id = c.rate_plan_id
GROUP BY 1, 2, rp.plan_type, s.segment_code;

-- Margin at site x month x rate-plan grain, unrounded, for a given wholesale price.
-- Revenue model as in query #5:
--   FIXED    billed rate = price_per_mwh
--   FLOATING billed rate = clamp(wholesale + adder, floor, cap)  (NULL floor/cap ignored)
CREATE FUNCTION dash_margin_detail(p_wholesale numeric)
RETURNS TABLE (
    site_id         bigint,
    segment_code    text,
    month           date,
    rate_plan_id    bigint,
    plan_name       text,
    plan_type       text,
    consumption_mwh numeric,
    revenue         numeric,
    wholesale_cost  numeric,
    gross_margin    numeric
)
LANGUAGE sql STABLE AS $$
    SELECT
        u.site_id,
        u.segment_code,
        u.month,
        u.rate_plan_id,
        rp.plan_name,
        u.plan_type,
        u.consumption_mwh,
        u.consumption_mwh * r.billed_rate,
        u.consumption_mwh * p_wholesale,
        u.consumption_mwh * (r.billed_rate - p_wholesale)
    FROM mv_site_month_usage u
    JOIN rate_plan rp ON rp.rate_plan_id = u.rate_plan_id
    LEFT JOIN fixed_rate_plan    f  ON f.rate_plan_id  = u.rate_plan_id
    LEFT JOIN floating_rate_plan fl ON fl.rate_plan_id = u.rate_plan_id
    CROSS JOIN LATERAL (
        SELECT CASE u.plan_type
                   WHEN 'FIXED'    THEN f.price_per_mwh
                   WHEN 'FLOATING' THEN LEAST(fl.cap_per_mwh,
                                              GREATEST(fl.floor_per_mwh, p_wholesale + fl.adder_per_mwh))
               END AS billed_rate
    ) r
$$;

-- Query #5's exact output (same grain, columns and rounding) for a given wholesale price.
CREATE FUNCTION dash_margin_site_month(p_wholesale numeric)
RETURNS TABLE (
    site_id         bigint,
    segment_code    text,
    month           date,
    plan_type       text,
    consumption_mwh numeric,
    revenue         numeric,
    wholesale_cost  numeric,
    gross_margin    numeric
)
LANGUAGE sql STABLE AS $$
    SELECT
        site_id,
        segment_code,
        month,
        plan_type,
        ROUND(SUM(consumption_mwh), 3),
        ROUND(SUM(revenue), 2),
        ROUND(SUM(wholesale_cost), 2),
        ROUND(SUM(gross_margin), 2)
    FROM dash_margin_detail(p_wholesale)
    GROUP BY site_id, segment_code, month, plan_type
    ORDER BY site_id, month
$$;
