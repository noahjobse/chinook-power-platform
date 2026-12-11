-- Query 6: Consumption and revenue split by fixed vs floating plan
-- Category: conditional aggregation
--
-- Business question: how much of our volume (and revenue) sits on fixed vs floating plans? A
-- portfolio-exposure KPI.
--
-- Tables/columns: meter_reading -> meter -> site -> contract_site -> contract
--                 -> rate_plan.plan_type.
-- Technique hint: GROUP BY plan_type, or SUM(CASE WHEN plan_type='FIXED' THEN ... END), with a
--                 share-of-total column.
--
SELECT
    COUNT(DISTINCT cs.site_id)    FILTER (WHERE rp.plan_type = 'FIXED')          AS fixed_sites,
    ROUND(SUM(mr.consumption_mwh) FILTER (WHERE rp.plan_type = 'FIXED'), 2)      AS fixed_mwh,
    COUNT(DISTINCT cs.site_id)    FILTER (WHERE rp.plan_type = 'FLOATING')       AS floating_sites,
    ROUND(SUM(mr.consumption_mwh) FILTER (WHERE rp.plan_type = 'FLOATING'), 2)   AS floating_mwh,
    ROUND(100.0 * SUM(mr.consumption_mwh) FILTER (WHERE rp.plan_type = 'FLOATING')
          / NULLIF(SUM(mr.consumption_mwh), 0), 1)                               AS floating_share_pct
FROM contract        c
JOIN rate_plan       rp ON rp.rate_plan_id = c.rate_plan_id
JOIN contract_site   cs ON cs.contract_id  = c.contract_id
JOIN meter           m  ON m.site_id       = cs.site_id
JOIN meter_reading   mr ON mr.meter_id     = m.meter_id
WHERE c.contract_status = 'ACTIVE';
