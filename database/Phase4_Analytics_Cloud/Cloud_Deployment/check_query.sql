-- Baseline for the Neon deployment: one row count per warehouse table, one total, one known record.
-- Run the same file on local and on Neon after a restore; the output must be identical.
SELECT 'dim_date' AS item, count(*)::text AS value FROM warehouse.dim_date
UNION ALL SELECT 'dim_site',      count(*)::text FROM warehouse.dim_site
UNION ALL SELECT 'dim_segment',   count(*)::text FROM warehouse.dim_segment
UNION ALL SELECT 'dim_rate_plan', count(*)::text FROM warehouse.dim_rate_plan
UNION ALL SELECT 'fact_site_day', count(*)::text FROM warehouse.fact_site_day
UNION ALL SELECT 'TOTAL gross_margin', round(sum(gross_margin), 2)::text FROM warehouse.fact_site_day
UNION ALL SELECT 'KNOWN RECORD (site 1, 2025-06-15): consumption_mwh | revenue | gross_margin',
       f.consumption_mwh::text || ' | ' || round(f.revenue, 2)::text || ' | ' || round(f.gross_margin, 2)::text
FROM warehouse.fact_site_day f
JOIN warehouse.dim_site s USING (site_key)
WHERE s.site_id = (SELECT min(site_id) FROM warehouse.dim_site) AND f.date_key = 20250615
ORDER BY 1;
