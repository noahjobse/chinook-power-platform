-- Query 7: View -- each site's current active contract and plan
-- Category: views
--
-- Business question: a reusable, readable view answering "what is site X on right now?" that the
-- other queries and the dashboards can build on.
--
-- Tables/columns: site -> contract_site (current period: start_date <= today AND
--                 (end_date IS NULL OR end_date > today)) -> contract (ACTIVE) -> rate_plan
--                 (+ subtype pricing). One row per currently-covered site.
-- Technique hint: CREATE VIEW v_active_contract_site AS SELECT ...; expose site_id, segment,
--                 contract_number, plan_type, and the effective price fields.
--
-- Written by Claude Code (Noah was out sick) to unblock Altesse's dashboards.
-- Relies on the contract_site_no_overlap EXCLUDE constraint: at most one active
-- contract covers a site at a time, so no DISTINCT ON is needed here.

CREATE OR REPLACE VIEW v_active_contract_site AS
SELECT
    cs.site_id,
    s.segment_code,
    c.contract_id,
    c.contract_number,
    rp.rate_plan_id,
    rp.plan_type,
    f.price_per_mwh,       -- set for FIXED plans, NULL for FLOATING
    fl.adder_per_mwh,      -- set for FLOATING plans, NULL for FIXED
    fl.floor_per_mwh,
    fl.cap_per_mwh,
    cs.start_date AS coverage_start,
    cs.end_date   AS coverage_end
FROM contract_site cs
JOIN contract  c  ON c.contract_id = cs.contract_id
                 AND c.contract_status = 'ACTIVE'
JOIN site      s  ON s.site_id = cs.site_id
JOIN rate_plan rp ON rp.rate_plan_id = c.rate_plan_id
LEFT JOIN fixed_rate_plan    f  ON f.rate_plan_id  = rp.rate_plan_id
LEFT JOIN floating_rate_plan fl ON fl.rate_plan_id = rp.rate_plan_id
WHERE cs.start_date <= current_date
  AND (cs.end_date IS NULL OR cs.end_date > current_date);
