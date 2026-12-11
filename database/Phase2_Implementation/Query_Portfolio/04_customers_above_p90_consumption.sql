-- Query 4: Customers above the 90th percentile of total consumption
-- Category: subquery + window
--
-- Business question: who are our heaviest customers (top decile by total energy)?
--
-- Tables/columns: meter_reading -> meter -> site -> customer. Sum per customer.
-- Technique hint: compute per-customer totals (CTE), then compare to
--                 percentile_cont(0.9) WITHIN GROUP (ORDER BY total), or use
--                 NTILE(10) / PERCENT_RANK() OVER (ORDER BY total). Return the top decile.
--
WITH customer_total AS (
    SELECT
        c.customer_id,
        c.legal_name,
        SUM(mr.consumption_mwh) AS total_mwh
    FROM customer      c
    JOIN site          s  ON s.customer_id = c.customer_id
    JOIN meter         m  ON m.site_id     = s.site_id
    JOIN meter_reading mr ON mr.meter_id   = m.meter_id
    GROUP BY c.customer_id, c.legal_name
),
threshold AS (
    SELECT percentile_cont(0.9) WITHIN GROUP (ORDER BY total_mwh) AS p90
    FROM customer_total
)
SELECT
    ct.customer_id,
    ct.legal_name,
    ROUND(ct.total_mwh, 2) AS total_mwh,
    ROUND(t.p90::numeric, 2) AS p90_threshold
FROM customer_total ct
CROSS JOIN threshold t
WHERE ct.total_mwh > t.p90
ORDER BY ct.total_mwh DESC;
