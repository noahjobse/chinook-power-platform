-- ============================================================================
-- Phase 4 · Warehouse acceptance checks (owner: Altesse). Run after ETL/02_etl.sql.
--   psql "$DATABASE_URL" -f Warehouse_Schema/warehouse_checks.sql
-- Every check prints a row with ok = true when the warehouse matches the design.
-- Needs the operational tables (run locally, not on Neon).
-- ============================================================================
\pset pager off
SET TIME ZONE 'UTC';

\echo '--- Row counts ---'
SELECT 'dim_date' AS table_name, count(*) AS rows FROM warehouse.dim_date
UNION ALL SELECT 'dim_site', count(*) FROM warehouse.dim_site
UNION ALL SELECT 'dim_segment', count(*) FROM warehouse.dim_segment
UNION ALL SELECT 'dim_rate_plan', count(*) FROM warehouse.dim_rate_plan
UNION ALL SELECT 'fact_site_day', count(*) FROM warehouse.fact_site_day;

\echo '--- Checks ---'
WITH src_days AS (   -- site-days that have covered readings in the operational data
    SELECT count(*) AS n FROM (
        SELECT DISTINCT m.site_id, (mr.reading_ts AT TIME ZONE 'UTC')::date
        FROM meter_reading mr
        JOIN meter m USING (meter_id)
        JOIN contract_site cs
          ON cs.site_id = m.site_id
         AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
         AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
    ) x
),
src_totals AS (      -- the same readings, summed, as query #5 counts them
    SELECT count(*) AS readings, sum(mr.consumption_mwh) AS mwh
    FROM meter_reading mr
    JOIN meter m USING (meter_id)
    JOIN contract_site cs
      ON cs.site_id = m.site_id
     AND (mr.reading_ts AT TIME ZONE 'UTC')::date >= cs.start_date
     AND (cs.end_date IS NULL OR (mr.reading_ts AT TIME ZONE 'UTC')::date < cs.end_date)
)
SELECT 'one fact row per covered site-day' AS check_name,
       (SELECT count(*) FROM warehouse.fact_site_day) = (SELECT n FROM src_days) AS ok
UNION ALL
SELECT 'every covered reading counted once',
       (SELECT sum(reading_count) FROM warehouse.fact_site_day) = (SELECT readings FROM src_totals)
UNION ALL
SELECT 'total consumption equals source',
       (SELECT sum(consumption_mwh) FROM warehouse.fact_site_day) = (SELECT mwh FROM src_totals)
UNION ALL
SELECT 'every site and segment and plan in its dimension',
       (SELECT count(*) FROM warehouse.dim_site) = (SELECT count(*) FROM site)
   AND (SELECT count(*) FROM warehouse.dim_segment) = (SELECT count(*) FROM segment)
   AND (SELECT count(*) FROM warehouse.dim_rate_plan) = (SELECT count(*) FROM rate_plan)
UNION ALL
SELECT 'dim_date covers every fact day with no gaps',
       (SELECT count(*) FROM warehouse.dim_date)
         = (SELECT max(full_date) - min(full_date) + 1 FROM warehouse.dim_date)
   AND NOT EXISTS (SELECT 1 FROM warehouse.fact_site_day f
                   LEFT JOIN warehouse.dim_date d USING (date_key) WHERE d.date_key IS NULL);

\echo '--- Reconciliation with query #5 (monthly margin per site); 0 = identical ---'
WITH wh AS (
    SELECT s.site_id, g.segment_code, make_date(d.year, d.month, 1) AS month, p.plan_type,
           round(sum(f.consumption_mwh), 3) AS consumption_mwh,
           round(sum(f.revenue), 2)         AS revenue,
           round(sum(f.wholesale_cost), 2)  AS wholesale_cost,
           round(sum(f.gross_margin), 2)    AS gross_margin
    FROM warehouse.fact_site_day f
    JOIN warehouse.dim_date d      USING (date_key)
    JOIN warehouse.dim_site s      USING (site_key)
    JOIN warehouse.dim_segment g   USING (segment_key)
    JOIN warehouse.dim_rate_plan p USING (rate_plan_key)
    GROUP BY s.site_id, g.segment_code, make_date(d.year, d.month, 1), p.plan_type
),
q5 AS (   -- query #5, inlined (constant $50/MWh wholesale)
    SELECT s.site_id, s.segment_code, date_trunc('month', mr.reading_ts)::date AS month, rp.plan_type,
           round(sum(mr.consumption_mwh), 3) AS consumption_mwh,
           round(sum(mr.consumption_mwh * CASE rp.plan_type
                   WHEN 'FIXED' THEN f.price_per_mwh
                   WHEN 'FLOATING' THEN LEAST(fl.cap_per_mwh, GREATEST(fl.floor_per_mwh, 50.00 + fl.adder_per_mwh))
               END), 2) AS revenue,
           round(sum(mr.consumption_mwh * 50.00), 2) AS wholesale_cost,
           round(sum(mr.consumption_mwh * (CASE rp.plan_type
                   WHEN 'FIXED' THEN f.price_per_mwh
                   WHEN 'FLOATING' THEN LEAST(fl.cap_per_mwh, GREATEST(fl.floor_per_mwh, 50.00 + fl.adder_per_mwh))
               END - 50.00)), 2) AS gross_margin
    FROM meter_reading mr
    JOIN meter m  ON m.meter_id = mr.meter_id
    JOIN site s   ON s.site_id  = m.site_id
    JOIN contract_site cs
      ON cs.site_id = s.site_id
     AND mr.reading_ts::date >= cs.start_date
     AND (cs.end_date IS NULL OR mr.reading_ts::date < cs.end_date)
    JOIN contract c   ON c.contract_id = cs.contract_id
    JOIN rate_plan rp ON rp.rate_plan_id = c.rate_plan_id
    LEFT JOIN fixed_rate_plan f     ON f.rate_plan_id  = rp.rate_plan_id
    LEFT JOIN floating_rate_plan fl ON fl.rate_plan_id = rp.rate_plan_id
    GROUP BY s.site_id, s.segment_code, 3, rp.plan_type
)
SELECT (SELECT count(*) FROM (SELECT * FROM wh EXCEPT ALL SELECT * FROM q5) a) AS rows_only_in_warehouse,
       (SELECT count(*) FROM (SELECT * FROM q5 EXCEPT ALL SELECT * FROM wh) b) AS rows_only_in_query_5;

\echo '--- Size (Neon free limit 0.5 GB) ---'
SELECT pg_size_pretty(sum(pg_total_relation_size(c.oid))) AS warehouse_size
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'warehouse' AND c.relkind = 'r';
