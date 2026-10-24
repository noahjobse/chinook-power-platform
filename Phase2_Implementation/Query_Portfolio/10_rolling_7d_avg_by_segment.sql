-- Query 10: Rolling 7-day average consumption per segment
-- Category: window / trend
--
-- Business question: a smoothed daily demand trend per segment (7-day moving average) to see
-- seasonality without day-to-day noise.
--
-- Tables/columns: meter_reading -> meter -> site -> segment. Roll up to daily per segment first.
-- Technique hint: daily SUM per segment (CTE), then AVG(...) OVER (PARTITION BY segment
--                 ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW).
--
WITH daily AS (
    SELECT
        s.segment_code,
        date_trunc('day', mr.reading_ts)::date AS day,
        SUM(mr.consumption_mwh)                AS daily_mwh
    FROM meter_reading mr
    JOIN meter m ON m.meter_id = mr.meter_id
    JOIN site  s ON s.site_id  = m.site_id
    GROUP BY s.segment_code, day
)
SELECT
    segment_code,
    day,
    ROUND(daily_mwh, 2) AS daily_mwh,
    ROUND(AVG(daily_mwh) OVER (
        PARTITION BY segment_code
        ORDER BY day
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_7d_avg_mwh
FROM daily
ORDER BY segment_code, day;
