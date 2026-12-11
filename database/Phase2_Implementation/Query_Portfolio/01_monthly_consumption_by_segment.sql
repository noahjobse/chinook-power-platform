-- Query 1: Total consumption per month per customer segment
-- Category: aggregation + grouping
--
-- Business question: how much energy (MWh) does each segment (RES, SML_COMM) consume per
-- calendar month? A basic trend / resource-use report.
--
-- Tables/columns: meter_reading(reading_ts, consumption_mwh) -> meter(site_id)
--                 -> site(segment_code). Group by month + segment_code.
-- Technique hint: date_trunc('month', reading_ts), SUM(consumption_mwh), GROUP BY, ORDER BY.
--
SELECT
    date_trunc('month', mr.reading_ts)::date AS month,
    s.segment_code,
    SUM(mr.consumption_mwh)                  AS total_mwh
FROM meter_reading mr
JOIN meter m ON m.meter_id = mr.meter_id
JOIN site  s ON s.site_id  = m.site_id
GROUP BY month, s.segment_code
ORDER BY month, s.segment_code;
