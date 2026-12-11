-- Query 2: Top 10 sites by annual consumption
-- Category: business insight / KPI (window rank)
--
-- Business question: which 10 sites consumed the most in a given year, and what is their rank?
--
-- Tables/columns: meter_reading -> meter -> site (+ customer.legal_name for context).
--                 Filter one year via reading_ts.
-- Technique hint: SUM per site, then RANK() / ROW_NUMBER() OVER (ORDER BY total DESC), or
--                 ORDER BY total DESC LIMIT 10. Show site, segment, total_mwh, rank.
--
SELECT
    s.site_id,
    s.segment_code,
    c.legal_name                AS customer,
    SUM(mr.consumption_mwh)     AS total_mwh_2025
FROM meter_reading mr
JOIN meter    m ON m.meter_id    = mr.meter_id
JOIN site     s ON s.site_id     = m.site_id
JOIN customer c ON c.customer_id = s.customer_id
WHERE mr.reading_ts >= DATE '2025-01-01'
  AND mr.reading_ts <  DATE '2026-01-01'
GROUP BY s.site_id, s.segment_code, c.legal_name
ORDER BY total_mwh_2025 DESC, s.site_id   -- site_id breaks any tie deterministically
LIMIT 10;
