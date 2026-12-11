-- ============================================================================
-- Phase 4 · ETL: operational tables (public) -> star schema (warehouse). Owner: Melody.
--
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f Warehouse_Schema/01_warehouse.sql   -- once, or to rebuild
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f ETL/02_etl.sql                      -- every load
--   psql "$DATABASE_URL" -f Warehouse_Schema/warehouse_checks.sql                  -- acceptance test
--
-- Strategy: full truncate-and-reload in ONE transaction. Rerunning it gives the same rows, the same
-- surrogate keys (RESTART IDENTITY) and the same totals; if any step fails, nothing changes.
-- Runs locally, where the source tables are. Neon gets the result with pg_dump -n warehouse.
--
-- Every transformation below is numbered T1-T8; ETL/transformation_log.md says, for each one,
-- what was wrong in the source, what this script does about it and how we checked it.
-- Margin rules are query #5's: FIXED bills price_per_mwh; FLOATING bills
-- clamp(50 + adder, floor, cap); wholesale is a constant $50.00/MWh (AESO pool price not ingested).
-- ============================================================================
\set ON_ERROR_STOP on
\pset pager off

-- T1: readings are timestamptz, and ::date uses the session time zone, so the same reading could
-- fall on a different day on another machine. Pin the session to UTC; every day below is also
-- computed explicitly with AT TIME ZONE 'UTC'.
SET TIME ZONE 'UTC';

BEGIN;

TRUNCATE warehouse.fact_site_day,
         warehouse.dim_date,
         warehouse.dim_site,
         warehouse.dim_segment,
         warehouse.dim_rate_plan
RESTART IDENTITY;

-- ---------------------------------------------------------------------------
-- dim_segment (T2: copied as is; natural key segment_code kept, surrogate key added)
-- ---------------------------------------------------------------------------
INSERT INTO warehouse.dim_segment (segment_code, segment_description)
SELECT segment_code, description
FROM public.segment
ORDER BY segment_code;

-- ---------------------------------------------------------------------------
-- dim_rate_plan (T3: a plan's terms are split across rate_plan and one of two subtype tables;
-- flatten them into one row per plan, so pricing needs no subtype joins at query time)
-- ---------------------------------------------------------------------------
INSERT INTO warehouse.dim_rate_plan
       (rate_plan_id, plan_name, plan_type, price_per_mwh, adder_per_mwh, floor_per_mwh, cap_per_mwh)
SELECT rp.rate_plan_id, rp.plan_name, rp.plan_type,
       f.price_per_mwh, fl.adder_per_mwh, fl.floor_per_mwh, fl.cap_per_mwh
FROM public.rate_plan rp
LEFT JOIN public.fixed_rate_plan    f  ON f.rate_plan_id  = rp.rate_plan_id
LEFT JOIN public.floating_rate_plan fl ON fl.rate_plan_id = rp.rate_plan_id
ORDER BY rp.rate_plan_id;

-- ---------------------------------------------------------------------------
-- dim_site (T4: site and customer are separate normalized tables; denormalize the customer's
-- name and type onto the site so slicing by customer type or city is one join)
-- ---------------------------------------------------------------------------
INSERT INTO warehouse.dim_site
       (site_id, city, province, postal_code, site_status, customer_id, customer_name, customer_type)
SELECT s.site_id, s.city, s.province, s.postal_code, s.site_status,
       c.customer_id, c.legal_name, c.customer_type
FROM public.site s
JOIN public.customer c ON c.customer_id = s.customer_id
ORDER BY s.site_id;

-- ---------------------------------------------------------------------------
-- dim_date (T5: no calendar table exists in the source; generate one row per UTC day from the
-- first to the last covered reading, with the day -> month -> quarter -> year hierarchy)
-- ---------------------------------------------------------------------------
INSERT INTO warehouse.dim_date
       (date_key, full_date, day_of_month, day_of_week, day_name, is_weekend, iso_week,
        month, month_name, quarter, year, season)
SELECT to_char(d, 'YYYYMMDD')::integer,
       d,
       extract(day     FROM d)::smallint,
       extract(isodow  FROM d)::smallint,
       to_char(d, 'FMDay'),
       extract(isodow  FROM d) IN (6, 7),
       extract(week    FROM d)::smallint,
       extract(month   FROM d)::smallint,
       to_char(d, 'FMMonth'),
       extract(quarter FROM d)::smallint,
       extract(year    FROM d)::smallint,
       CASE WHEN extract(month FROM d) IN (12, 1, 2) THEN 'WINTER'
            WHEN extract(month FROM d) IN (3, 4, 5)  THEN 'SPRING'
            WHEN extract(month FROM d) IN (6, 7, 8)  THEN 'SUMMER'
            ELSE 'FALL' END
FROM generate_series(
        (SELECT min((reading_ts AT TIME ZONE 'UTC')::date) FROM public.meter_reading),
        (SELECT max((reading_ts AT TIME ZONE 'UTC')::date) FROM public.meter_reading),
        interval '1 day') AS g(ts)
CROSS JOIN LATERAL (SELECT g.ts::date AS d) x
ORDER BY d;

-- ---------------------------------------------------------------------------
-- fact_site_day
--   T6: readings are hourly per METER; the grain is per SITE per UTC day. Roll up meter -> site
--       and hour -> day.
--   T7: the plan that priced a reading is not on the reading; it comes from the contract_site
--       period that contains the reading's UTC date. Readings outside every period earn nothing
--       and are left out (counted in the row-count report below).
--   T8: revenue depends on plan type; price each reading with query #5's rule, keep 8 decimal
--       places (no per-day rounding), and derive margin as revenue - cost so the CHECK holds.
-- ---------------------------------------------------------------------------
INSERT INTO warehouse.fact_site_day
       (date_key, site_key, segment_key, rate_plan_key, reading_count,
        consumption_mwh, revenue, wholesale_cost, gross_margin)
WITH covered AS (
    SELECT m.site_id,
           (mr.reading_ts AT TIME ZONE 'UTC')::date AS reading_day,
           mr.consumption_mwh,
           c.rate_plan_id
    FROM public.meter_reading mr
    JOIN public.meter         m  ON m.meter_id = mr.meter_id
    JOIN public.contract_site cs
      ON cs.site_id = m.site_id
     AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
     AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
    JOIN public.contract      c  ON c.contract_id = cs.contract_id
),
priced AS (
    SELECT cv.site_id, cv.reading_day, cv.consumption_mwh, p.rate_plan_key,
           CASE p.plan_type
               WHEN 'FIXED'    THEN p.price_per_mwh
               WHEN 'FLOATING' THEN LEAST(p.cap_per_mwh, GREATEST(p.floor_per_mwh, 50.00 + p.adder_per_mwh))
           END AS billed_rate
    FROM covered cv
    JOIN warehouse.dim_rate_plan p ON p.rate_plan_id = cv.rate_plan_id
),
daily AS (
    SELECT pr.site_id, pr.reading_day, pr.rate_plan_key,
           count(*)                              AS reading_count,
           sum(pr.consumption_mwh)               AS consumption_mwh,
           sum(pr.consumption_mwh * pr.billed_rate) AS revenue,
           sum(pr.consumption_mwh * 50.00)       AS wholesale_cost
    FROM priced pr
    GROUP BY pr.site_id, pr.reading_day, pr.rate_plan_key
)
SELECT dd.date_key, ds.site_key, dg.segment_key, dl.rate_plan_key, dl.reading_count,
       dl.consumption_mwh, dl.revenue, dl.wholesale_cost,
       dl.revenue - dl.wholesale_cost
FROM daily dl
JOIN warehouse.dim_date    dd ON dd.full_date = dl.reading_day
JOIN warehouse.dim_site    ds ON ds.site_id   = dl.site_id
JOIN public.site           s  ON s.site_id    = dl.site_id
JOIN warehouse.dim_segment dg ON dg.segment_code = s.segment_code
ORDER BY dd.date_key, ds.site_key;

COMMIT;

ANALYZE warehouse.dim_date, warehouse.dim_site, warehouse.dim_segment,
        warehouse.dim_rate_plan, warehouse.fact_site_day;

-- ---------------------------------------------------------------------------
-- Row counts, source to fact. Paste this output into transformation_log.md for each run.
-- ---------------------------------------------------------------------------
\echo '--- Row counts, source to fact ---'
WITH covered AS (
    SELECT m.site_id, (mr.reading_ts AT TIME ZONE 'UTC')::date AS reading_day
    FROM public.meter_reading mr
    JOIN public.meter m ON m.meter_id = mr.meter_id
    JOIN public.contract_site cs
      ON cs.site_id = m.site_id
     AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
     AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
)
SELECT 1 AS step, 'meter_reading rows (source, hourly per meter)' AS stage,
       (SELECT count(*) FROM public.meter_reading) AS rows
UNION ALL SELECT 2, 'readings covered by a contract_site period (T7)', (SELECT count(*) FROM covered)
UNION ALL SELECT 3, 'distinct covered site-days (T6)',
       (SELECT count(*) FROM (SELECT DISTINCT site_id, reading_day FROM covered) x)
UNION ALL SELECT 4, 'fact_site_day rows (loaded)',      (SELECT count(*) FROM warehouse.fact_site_day)
UNION ALL SELECT 5, 'sum(reading_count) in the fact',   (SELECT sum(reading_count) FROM warehouse.fact_site_day)
UNION ALL SELECT 6, 'dim_site rows (source site)',      (SELECT count(*) FROM warehouse.dim_site)
UNION ALL SELECT 7, 'dim_segment rows (source segment)',(SELECT count(*) FROM warehouse.dim_segment)
UNION ALL SELECT 8, 'dim_rate_plan rows (source rate_plan)', (SELECT count(*) FROM warehouse.dim_rate_plan)
UNION ALL SELECT 9, 'dim_date rows (generated days)',   (SELECT count(*) FROM warehouse.dim_date)
ORDER BY step;

\echo '--- Run fingerprint (identical on every run of the same source) ---'
SELECT round(sum(consumption_mwh), 6) AS total_mwh,
       round(sum(revenue), 2)         AS total_revenue,
       round(sum(wholesale_cost), 2)  AS total_cost,
       round(sum(gross_margin), 2)    AS total_margin,
       md5(string_agg(date_key || ':' || site_key || ':' || rate_plan_key || ':' || gross_margin,
                      ',' ORDER BY date_key, site_key)) AS fact_md5
FROM warehouse.fact_site_day;
