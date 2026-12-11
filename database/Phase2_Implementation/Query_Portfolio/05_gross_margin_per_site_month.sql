-- Query 5: Gross margin per site per month (signature query)
-- Category: complex multi-join + business insight
--
-- Business question: what margin does each site earn per month = revenue billed to the customer
-- minus the wholesale cost of the energy? The core of the whole project.
--
-- Tables/columns: meter_reading -> meter -> site -> contract_site -> contract -> rate_plan
--                 (+ fixed_rate_plan.price_per_mwh / floating_rate_plan.adder_per_mwh + collar).
-- Revenue model (document your assumption): FIXED bills consumption * price_per_mwh; FLOATING
--   bills consumption * (reference_pool_price + adder), optionally collared. Until the AESO pool
--   price is ingested, use a constant reference price and state it.
-- Technique hint: join the active contract_site period covering each reading's month, branch on
--                 plan_type (LEFT JOIN both subtype tables, or CASE), SUM to month + site.
--
-- Written by Claude Code (Noah was out sick) to unblock Altesse's margin dashboard.
--
-- ASSUMPTION (stated for the report): AESO pool price is not ingested yet, so we use a
-- constant wholesale reference price of $50/MWh. This matches the data's fixed prices
-- ($45-52) and makes floating margin equal the adder. Swap the CTE value once the real
-- hourly pool price lands.
--
-- Revenue model:
--   FIXED    revenue rate = price_per_mwh
--   FLOATING revenue rate = clamp(wholesale + adder, floor, cap)   (collar ignored when NULL)
-- Cost = consumption * wholesale. Margin = consumption * (revenue_rate - wholesale).
-- Each reading is attributed to the contract_site whose coverage period contains it (the
-- no-overlap EXCLUDE constraint guarantees at most one). Contract status is not filtered:
-- coverage periods are the billing truth, and expired contracts still earned margin.

WITH params AS (
    SELECT 50.00::numeric AS wholesale_price
),
reading_priced AS (
    SELECT
        s.site_id,
        s.segment_code,
        date_trunc('month', mr.reading_ts)::date AS month,
        rp.plan_type,
        mr.consumption_mwh,
        p.wholesale_price,
        CASE rp.plan_type
            WHEN 'FIXED'    THEN f.price_per_mwh
            WHEN 'FLOATING' THEN LEAST(fl.cap_per_mwh,
                                       GREATEST(fl.floor_per_mwh,
                                                p.wholesale_price + fl.adder_per_mwh))
        END AS billed_rate
    FROM params p
    CROSS JOIN meter_reading mr
    JOIN meter     m  ON m.meter_id  = mr.meter_id
    JOIN site      s  ON s.site_id   = m.site_id
    JOIN contract_site cs
             ON cs.site_id = s.site_id
            AND mr.reading_ts::date >= cs.start_date
            AND (cs.end_date IS NULL OR mr.reading_ts::date < cs.end_date)
    JOIN contract  c  ON c.contract_id  = cs.contract_id
    JOIN rate_plan rp ON rp.rate_plan_id = c.rate_plan_id
    LEFT JOIN fixed_rate_plan    f  ON f.rate_plan_id  = rp.rate_plan_id
    LEFT JOIN floating_rate_plan fl ON fl.rate_plan_id = rp.rate_plan_id
)
SELECT
    site_id,
    segment_code,
    month,
    plan_type,
    ROUND(SUM(consumption_mwh), 3)                                  AS consumption_mwh,
    ROUND(SUM(consumption_mwh * billed_rate), 2)                    AS revenue,
    ROUND(SUM(consumption_mwh * wholesale_price), 2)                AS wholesale_cost,
    ROUND(SUM(consumption_mwh * (billed_rate - wholesale_price)), 2) AS gross_margin
FROM reading_priced
GROUP BY site_id, segment_code, month, plan_type
ORDER BY site_id, month;
